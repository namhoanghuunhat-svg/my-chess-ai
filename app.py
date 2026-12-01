from flask import Flask, render_template, request, jsonify
import chess
import chess.engine
from chess_ai import (
    STOCKFISH_PATH,
    _eval_to_cp,
    _evaluate_position,
    get_best_move,
    get_move_for_elo,
    review_game_moves,
)

app = Flask(__name__)

# Các nước khai cuộc phổ biến theo chuẩn sách giáo khoa (tính theo ply ở đầu ván)
COMMON_BOOK_MOVES = {
    1:  {"e4", "d4", "c4", "Nf3", "g3", "b3", "f4", "Nc3"},
    2:  {"e5", "c5", "e6", "c6", "Nf6", "d5", "g6", "d6", "b6", "a6", "Nc6", "e4", "d4", "c4", "Nc3", "Nf3", "Bb5", "Bc4", "Be2", "d3"},
    3:  {"Nf3", "Nc3", "Bc4", "Bb5", "d4", "c4", "d3", "g3", "Be2", "Nc6", "Nf6", "d6", "d5", "e6", "c6", "c5", "a6", "Be7", "Bc5", "g6"},
    4:  {"Bb5", "Bc4", "d4", "c4", "d3", "Ng5", "O-O", "Nc3", "Nf3", "Nc6", "Nf6", "d6", "d5", "e6", "c6", "a6", "Be7", "Bc5", "Bg4", "Nxd4"},
    5:  {"O-O", "Ba4", "d4", "c4", "d3", "Re1", "Nc3", "Nf3", "h3", "Be7", "Nf6", "b5", "d6", "d5", "e5", "c5", "O-O", "Bg4", "Nxd5", "a6"},
    6:  {"Re1", "d4", "c4", "d3", "h3", "Nbd2", "Be3", "O-O", "Nc3", "b5", "O-O", "d6", "d5", "Bb7", "Be7", "h6", "Nbd7", "c5", "a6"},
    7:  {"Bb3", "d4", "c4", "d3", "h3", "Nbd2", "c3", "a4", "O-O", "d6", "d5", "Bb7", "Na5", "Re8", "h6", "c5", "Be7"},
    8:  {"c3", "d4", "d3", "h3", "Nbd2", "a4", "Bc2", "O-O", "d6", "h6", "Re8", "Bb7", "Na5", "Qc7", "O-O", "c5"},
    9:  {"h3", "Nbd2", "d4", "d3", "a4", "Bc2", "Re1", "O-O", "Na5", "Bc2", "Bb7", "Re8", "h6", "Nd7", "c5", "d6"},
    10: {"Nbd2", "d4", "d3", "a4", "Bc2", "Re1", "Nf1", "O-O", "Bb7", "Re8", "h6", "Nd7", "Bf8", "c5", "Bf1", "d6"},
    11: {"d4", "d3", "a4", "Bc2", "Re1", "Nf1", "h3", "Bb7", "Re8", "h6", "Nd7", "Bf8", "c5", "Nb6"},
    12: {"d3", "d4", "a4", "Bc2", "Re1", "Nf1", "h3", "Bb7", "Re8", "h6", "Nd7", "Bf8", "c5", "Nb6"},
}


def classify_move(loss_for_mover, ply_index=None, san_move=None):
    if ply_index is not None and san_move is not None and ply_index <= 12:
        allowed = COMMON_BOOK_MOVES.get(ply_index)
        clean_san = san_move.replace("+", "").replace("#", "")
        if allowed and clean_san in allowed and loss_for_mover <= 1.25:
            return "book"

    if loss_for_mover <= 0.15:
        return "best"
    elif loss_for_mover <= 0.40:
        return "excellent"
    elif loss_for_mover <= 0.90:
        return "good"
    elif loss_for_mover <= 1.60:
        return "decent"
    elif loss_for_mover <= 3.00:
        return "mistake"
    else:
        return "blunder"


def _evaluate_with_stockfish_pair(board_before: chess.Board, board_after: chess.Board, time_limit: float = 0.25):
    """Mở Stockfish 1 lần duy nhất để đánh giá cả trước và sau nước đi."""
    if not STOCKFISH_PATH:
        best_mv, best_cp = get_best_move(board_before, max_depth=3, time_limit=1.0)
        if board_after.is_game_over():
            after_cp = 99999 if (board_after.is_checkmate() and not board_after.turn) else (-99999 if board_after.is_checkmate() else 0)
        else:
            after_cp = _evaluate_position(board_after)
        return best_mv, best_cp / 100.0, after_cp / 100.0

    engine = None
    try:
        engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
        engine.configure({"Threads": 1, "Hash": 16})

        pre_info = engine.analyse(board_before, chess.engine.Limit(time=time_limit))
        best_cp = _eval_to_cp(pre_info["score"]) if "score" in pre_info else 0
        pv_moves = pre_info.get("pv", [])
        best_mv = pv_moves[0] if pv_moves else None

        if board_after.is_game_over():
            if board_after.is_checkmate():
                after_cp = 99999 if not board_after.turn else -99999
            else:
                after_cp = 0
        else:
            post_info = engine.analyse(board_after, chess.engine.Limit(time=time_limit))
            after_cp = _eval_to_cp(post_info["score"]) if "score" in post_info else 0

        return best_mv, best_cp / 100.0, after_cp / 100.0
    finally:
        if engine is not None:
            try:
                engine.quit()
            except Exception:
                pass


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/ai_move", methods=["POST"])
def ai_move():
    data = request.json or {}
    fen = data.get("fen")
    elo = data.get("elo")
    depth = int(data.get("depth", 16))

    board = chess.Board(fen)
    if board.is_game_over():
        return jsonify({"move": None, "eval": 0, "game_over": True, "result": board.result()})

    if elo is not None:
        move, eval_score = get_move_for_elo(board, int(elo))
    else:
        move, eval_score = get_best_move(board, max_depth=depth, time_limit=2.0)

    return jsonify({
        "move": move.uci() if move else None,
        "eval": round(eval_score / 100, 2),
        "game_over": False
    })


@app.route("/analyze_move", methods=["POST"])
def analyze_move():
    data = request.json or {}
    fen_before = data.get("fen_before")
    fen_after = data.get("fen_after")
    ply_index = data.get("ply_index")
    san_move = data.get("san_move")

    try:
        board_before = chess.Board(fen_before)
        board_after = chess.Board(fen_after)
        mover_is_white = (board_before.turn == chess.WHITE)

        best_move, best_eval, after_eval = _evaluate_with_stockfish_pair(
            board_before, board_after, time_limit=0.25
        )

        loss = (best_eval - after_eval) if mover_is_white else (after_eval - best_eval)
        loss = max(0.0, loss)
        classification = classify_move(loss, ply_index=ply_index, san_move=san_move)

        return jsonify({
            "classification": classification,
            "best_move": best_move.uci() if best_move else None,
            "eval_after": round(after_eval, 2)
        })
    except Exception as e:
        return jsonify({
            "classification": "decent",
            "best_move": None,
            "eval_after": 0.0,
            "error": str(e)
        }), 200


@app.route("/game_review", methods=["POST"])
def game_review():
    data = request.json or {}
    moves = data.get("moves", [])
    if not isinstance(moves, list):
        return jsonify({"error": "moves must be a list"}), 400
    result = review_game_moves(moves, time_per_move=0.2)
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
