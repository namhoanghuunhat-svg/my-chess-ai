import chess
import os
import random
import shutil
from stockfish import Stockfish

rng = random.SystemRandom()

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000
}

OPENING_BOOK = {
    "": ["e2e4", "d2d4", "c2c4", "g1f3"],
    "e2e4": ["c7c5", "e7e5", "e7e6", "c7c6", "d7d6", "g8f6"],
    "d2d4": ["g8f6", "d7d5", "e7e6"],
    "c2c4": ["e7e5", "g8f6", "c7c5"],
    "g1f3": ["d7d5", "g8f6", "c7c5"],
    "e2e4 e7e5": ["g1f3", "f1c4", "b1c3"],
    "e2e4 e7e5 g1f3": ["b8c6", "g8f6"],
    "e2e4 c7c5": ["g1f3", "b1c3", "c2c3"],
    "d2d4 d7d5": ["c2c4", "g1f3", "c1f4"],
    "d2d4 g8f6": ["c2c4", "g1f3", "c1f4"]
}


def find_stockfish_binary():
    for candidate in ["stockfish", "/usr/games/stockfish", "/usr/bin/stockfish", "/usr/local/bin/stockfish"]:
        found = shutil.which(candidate) if not candidate.startswith("/") else (candidate if os.path.exists(candidate) else None)
        if found:
            return found
    return None


STOCKFISH_PATH = find_stockfish_binary()


def evaluate_board(board: chess.Board) -> int:
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
        return 0
    score = 0
    for piece in board.piece_map().values():
        val = PIECE_VALUES[piece.piece_type]
        score += val if piece.color == chess.WHITE else -val
    return score


def get_book_move(board: chess.Board):
    history_key = " ".join(m.uci() for m in board.move_stack)
    candidates = OPENING_BOOK.get(history_key)
    if not candidates:
        return None
    legal = set(board.legal_moves)
    valid = [chess.Move.from_uci(u) for u in candidates if chess.Move.from_uci(u) in legal]
    return rng.choice(valid) if valid else None


def get_best_move(board: chess.Board, max_depth: int = 12, time_limit: float = 0.8):
    if STOCKFISH_PATH:
        try:
            sf = Stockfish(path=STOCKFISH_PATH, depth=max_depth, parameters={"Threads": 1, "Hash": 32})
            sf.set_fen_position(board.fen())
            best_uci = sf.get_best_move_time(int(time_limit * 1000))
            if best_uci:
                mv = chess.Move.from_uci(best_uci)
                ev_info = sf.get_evaluation()
                if ev_info["type"] == "cp":
                    ev = ev_info["value"]
                else:
                    ev = 99999 if ev_info["value"] > 0 else -99999
                return mv, ev
        except Exception:
            pass

    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, evaluate_board(board)
    return rng.choice(legal_moves), evaluate_board(board)


def get_move_for_elo(board: chess.Board, elo: int):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, evaluate_board(board)

    if elo >= 1200:
        book_mv = get_book_move(board)
        if book_mv is not None:
            board.push(book_mv)
            ev = evaluate_board(board)
            board.pop()
            return book_mv, ev

    if STOCKFISH_PATH:
        try:
            clamped_elo = max(1320, min(2800, elo)) if elo >= 1320 else 1320
            sf = Stockfish(
                path=STOCKFISH_PATH,
                depth=12 if elo >= 1600 else 8,
                parameters={
                    "Threads": 1,
                    "Hash": 32,
                    "UCI_LimitStrength": True,
                    "UCI_Elo": clamped_elo
                }
            )
            sf.set_fen_position(board.fen())

            if elo < 1320:
                blunder_rate = max(0.08, (1320 - elo) / 1400.0)
                if rng.random() < blunder_rate:
                    mv = rng.choice(legal_moves)
                    board.push(mv)
                    ev = evaluate_board(board)
                    board.pop()
                    return mv, ev

            think_ms = 250 if elo <= 1200 else (450 if elo <= 1600 else 750)
            best_uci = sf.get_best_move_time(think_ms)
            if best_uci:
                mv = chess.Move.from_uci(best_uci)
                ev_info = sf.get_evaluation()
                ev = ev_info["value"] if ev_info["type"] == "cp" else (99999 if ev_info["value"] > 0 else -99999)
                return mv, ev
        except Exception:
            pass

    return get_best_move(board, max_depth=10, time_limit=0.6)
