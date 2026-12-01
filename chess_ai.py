import chess
import chess.engine
import os
import random

rng = random.SystemRandom()

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000
}


def find_stockfish_path():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    sf_dir = os.path.join(base_dir, "sf_bin")
    if os.path.isdir(sf_dir):
        for root, _, files in os.walk(sf_dir):
            for fname in sorted(files):
                if fname.endswith(".gz") or fname.endswith(".tar") or fname.endswith(".nnue") or fname.endswith(".txt") or fname.endswith(".md"):
                    continue
                full_path = os.path.join(root, fname)
                if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                    return full_path
    return None


STOCKFISH_PATH = find_stockfish_path()


def _eval_to_cp(score_obj: chess.engine.PovScore, turn: chess.Color) -> int:
    white_score = score_obj.white()
    if white_score.is_mate():
        mate_in = white_score.mate()
        if mate_in is None:
            return 0
        return 99999 if mate_in > 0 else -99999
    cp = white_score.score(mate_score=99999)
    return cp if cp is not None else 0


def _fallback_evaluate(board: chess.Board) -> int:
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
        return 0
    total = 0
    for piece in board.piece_map().values():
        val = PIECE_VALUES[piece.piece_type]
        total += val if piece.color == chess.WHITE else -val
    return total


def get_best_move(board: chess.Board, max_depth: int = 14, time_limit: float = 1.0):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, _fallback_evaluate(board)

    if STOCKFISH_PATH:
        engine = None
        try:
            engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
            engine.configure({"Threads": 1, "Hash": 16})
            result = engine.play(board, chess.engine.Limit(time=time_limit, depth=max_depth))
            info = engine.analyse(board, chess.engine.Limit(time=min(0.4, time_limit), depth=max(6, min(12, max_depth))))
            ev = _eval_to_cp(info["score"], board.turn) if "score" in info else 0
            if result.move in legal_moves:
                return result.move, ev
        except Exception:
            pass
        finally:
            if engine is not None:
                try:
                    engine.quit()
                except Exception:
                    pass

    mv = rng.choice(legal_moves)
    return mv, _fallback_evaluate(board)


def get_move_for_elo(board: chess.Board, elo: int):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, _fallback_evaluate(board)

    if STOCKFISH_PATH:
        engine = None
        try:
            engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
            # Stockfish UCI_Elo hỗ trợ giới hạn Elo trực tiếp (thường từ ~1320 trở lên)
            clamped_elo = max(1320, min(2850, int(elo)))
            engine.configure({
                "Threads": 1,
                "Hash": 16,
                "UCI_LimitStrength": True,
                "UCI_Elo": clamped_elo
            })

            # Với các mức dưới 1320 Elo, kết hợp thêm xác suất lệch nước để giữ đúng bậc yếu hơn
            if elo < 1320:
                blunder_chance = max(0.05, min(0.65, (1320 - elo) / 1500.0))
                if rng.random() < blunder_chance:
                    mv = rng.choice(legal_moves)
                    board.push(mv)
                    ev = _fallback_evaluate(board)
                    board.pop()
                    return mv, ev

            think_time = 0.25 if elo <= 1200 else (0.5 if elo <= 1600 else 0.9)
            result = engine.play(board, chess.engine.Limit(time=think_time))
            info = engine.analyse(board, chess.engine.Limit(time=0.25))
            ev = _eval_to_cp(info["score"], board.turn) if "score" in info else 0
            if result.move in legal_moves:
                return result.move, ev
        except Exception:
            pass
        finally:
            if engine is not None:
                try:
                    engine.quit()
                except Exception:
                    pass

    return get_best_move(board, max_depth=10, time_limit=0.6)
