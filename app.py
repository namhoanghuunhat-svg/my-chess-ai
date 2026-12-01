from flask import Flask, render_template, request, jsonify
import chess
from chess_ai import get_best_move, get_move_for_elo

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

    if loss_for_mover <= 0.05:
        return "best"
    elif loss_for_mover <= 0.30:
        return "good"
    elif loss_for_mover <= 0.75:
        return "decent"
    elif loss_for_mover <= 1.50:
        return "inaccuracy"
    elif loss_for_mover <= 3.00:
        return "mistake"
    else:
        return "blunder"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/ai_move", methods=["POST"])
def ai_move():
    data = request.json or {}
    fen = data.get("fen")
    elo = data.get("elo")
    depth = int(data.get("depth", 3))

    board = chess.Board(fen)
    if board.is_game_over():
        return jsonify({"move": None, "eval": 0, "game_over": True, "result": board.result()})

    if elo is not None:
        move, eval_score = get_move_for_elo(board, int(elo))
    else:
        move, eval_score = get_best_move(board, depth)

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
        mover_is_white = (board_before.turn == chess.WHITE)

        best_move, best_eval_cp = get_best_move(board_before, 2)
        best_eval = best_eval_cp / 100.0

        board_after = chess.Board(fen_after)
        if board_after.is_game_over():
            if board_after.is_checkmate():
                after_eval = 99.0 if not board_after.turn else -99.0
            else:
                after_eval = 0.0
        else:
            _, after_eval_cp = get_best_move(board_after, 2)
            after_eval = after_eval_cp / 100.0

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


if __name__ == "__main__":
    app.run(debug=True)