import chess
import chess.engine
import os
import random
import time

rng = random.SystemRandom()

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000
}

PAWN_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 22, 22,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0
]

KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 12, 16, 16, 12,  0,-30,
    -30,  5, 16, 22, 22, 16,  5,-30,
    -30,  0, 16, 22, 22, 16,  0,-30,
    -30,  5, 12, 16, 16, 12,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50
]

BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  8, 12, 12,  8,  0,-10,
    -10,  5,  8, 12, 12,  8,  5,-10,
    -10,  0, 12, 12, 12, 12,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20
]

ROOK_PST = [
      0,  0,  0,  0,  0,  0,  0,  0,
      5, 10, 10, 10, 10, 10, 10,  5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
      0,  0,  0,  5,  5,  0,  0,  0
]

QUEEN_PST = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20
]

KING_PST = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20
]

PST_MAP = {
    chess.PAWN: PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK: ROOK_PST,
    chess.QUEEN: QUEEN_PST,
    chess.KING: KING_PST
}


def find_stockfish_path():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    search_dirs = [os.path.join(base_dir, "sf_bin"), "/opt/render/project/src/sf_bin"]
    for sf_dir in search_dirs:
        if os.path.isdir(sf_dir):
            for root, _, files in os.walk(sf_dir):
                for fname in sorted(files):
                    lower = fname.lower()
                    if "stockfish" not in lower:
                        continue
                    if lower.endswith((".gz", ".tar", ".tgz", ".zip", ".nnue", ".txt", ".md", ".py")):
                        continue
                    full_path = os.path.join(root, fname)
                    if os.path.isfile(full_path):
                        try:
                            os.chmod(full_path, 0o755)
                        except Exception:
                            pass
                        if os.access(full_path, os.X_OK):
                            return full_path
    return None


STOCKFISH_PATH = find_stockfish_path()
print(f"[AI INIT] STOCKFISH_PATH = {STOCKFISH_PATH}", flush=True)


def _eval_to_cp(score_obj: chess.engine.PovScore) -> int:
    white_score = score_obj.white()
    if white_score.is_mate():
        mate_in = white_score.mate()
        if mate_in is None:
            return 0
        return 99999 if mate_in > 0 else -99999
    cp = white_score.score(mate_score=99999)
    return cp if cp is not None else 0


def _evaluate_position(board: chess.Board) -> int:
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
        return 0
    total = 0
    for sq, piece in board.piece_map().items():
        val = PIECE_VALUES[piece.piece_type]
        pst = PST_MAP[piece.piece_type]
        if piece.color == chess.WHITE:
            total += val + pst[chess.square_mirror(sq)]
        else:
            total -= val + pst[sq]
    return total


class _SearchTimeout(Exception):
    pass


def _alpha_beta(board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool, deadline: float) -> int:
    if time.monotonic() > deadline:
        raise _SearchTimeout()
    if depth == 0 or board.is_game_over():
        return _evaluate_position(board)

    moves = list(board.legal_moves)
    moves.sort(key=lambda m: (board.is_capture(m), m.promotion is not None, board.gives_check(m)), reverse=True)

    if maximizing:
        val = -100000
        for mv in moves:
            board.push(mv)
            val = max(val, _alpha_beta(board, depth - 1, alpha, beta, False, deadline))
            board.pop()
            alpha = max(alpha, val)
            if beta <= alpha:
                break
        return val
    else:
        val = 100000
        for mv in moves:
            board.push(mv)
            val = min(val, _alpha_beta(board, depth - 1, alpha, beta, True, deadline))
            board.pop()
            beta = min(beta, val)
            if beta <= alpha:
                break
        return val


def _deep_fallback_move(board: chess.Board, max_depth: int = 3, time_limit: float = 2.0):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, _evaluate_position(board)

    maximizing = (board.turn == chess.WHITE)
    legal_moves.sort(key=lambda m: (board.is_capture(m), m.promotion is not None, board.gives_check(m)), reverse=True)
    best_move = legal_moves[0]
    best_score = -100000 if maximizing else 100000
    deadline = time.monotonic() + time_limit

    for d in range(1, max_depth + 1):
        try:
            iter_best = best_move
            iter_score = -100000 if maximizing else 100000
            alpha = -100000
            beta = 100000
            for mv in legal_moves:
                board.push(mv)
                sc = _alpha_beta(board, d - 1, alpha, beta, not maximizing, deadline)
                board.pop()
                if maximizing:
                    if sc > iter_score:
                        iter_score = sc
                        iter_best = mv
                    alpha = max(alpha, sc)
                else:
                    if sc < iter_score:
                        iter_score = sc
                        iter_best = mv
                    beta = min(beta, sc)
            best_move = iter_best
            best_score = iter_score
        except _SearchTimeout:
            break

    return best_move, best_score


def get_best_move(board: chess.Board, max_depth: int = 16, time_limit: float = 2.0):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, _evaluate_position(board)

    if STOCKFISH_PATH:
        engine = None
        try:
            engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
            engine.configure({"Threads": 1, "Hash": 16})
            result = engine.play(board, chess.engine.Limit(time=time_limit, depth=max_depth))
            info = engine.analyse(board, chess.engine.Limit(time=0.4))
            ev = _eval_to_cp(info["score"]) if "score" in info else 0
            if result.move in legal_moves:
                return result.move, ev
        except Exception as e:
            print(f"[STOCKFISH ERROR in get_best_move]: {e}", flush=True)
        finally:
            if engine is not None:
                try:
                    engine.quit()
                except Exception:
                    pass

    return _deep_fallback_move(board, max_depth=3, time_limit=2.0)


def get_move_for_elo(board: chess.Board, elo: int):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, _evaluate_position(board)

    if STOCKFISH_PATH:
        engine = None
        try:
            engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
            clamped_elo = max(1320, min(2850, int(elo)))
            engine.configure({
                "Threads": 1,
                "Hash": 16,
                "UCI_LimitStrength": True,
                "UCI_Elo": clamped_elo
            })

            if elo < 1320:
                blunder_chance = max(0.05, min(0.65, (1320 - elo) / 1500.0))
                if rng.random() < blunder_chance:
                    mv = rng.choice(legal_moves)
                    board.push(mv)
                    ev = _evaluate_position(board)
                    board.pop()
                    return mv, ev

            think_time = 0.6 if elo <= 1200 else (1.5 if elo <= 1600 else 2.5)
            result = engine.play(board, chess.engine.Limit(time=think_time))
            info = engine.analyse(board, chess.engine.Limit(time=0.35))
            ev = _eval_to_cp(info["score"]) if "score" in info else 0
            if result.move in legal_moves:
                return result.move, ev
        except Exception as e:
            print(f"[STOCKFISH ERROR in get_move_for_elo]: {e}", flush=True)
        finally:
            if engine is not None:
                try:
                    engine.quit()
                except Exception:
                    pass

    depth = 2 if elo <= 1200 else 3
    t_limit = 1.2 if elo <= 1200 else 2.2
    return _deep_fallback_move(board, max_depth=depth, time_limit=t_limit)


def _classify_move(cp_loss: int, is_book: bool = False) -> str:
    if is_book:
        return "Book"
    if cp_loss <= 15:
        return "Best"
    if cp_loss <= 40:
        return "Excellent"
    if cp_loss <= 90:
        return "Good"
    if cp_loss <= 160:
        return "Decent"
    if cp_loss <= 300:
        return "Mistake"
    return "Blunder"


def review_game_moves(moves_uci: list[str], time_per_move: float = 0.2):
    board = chess.Board()
    reviews = []
    eval_history = [0]

    if not STOCKFISH_PATH:
        for idx, uci_str in enumerate(moves_uci):
            mv = chess.Move.from_uci(uci_str)
            if mv not in board.legal_moves:
                break
            san_str = board.san(mv)
            board.push(mv)
            sc = _evaluate_position(board)
            eval_history.append(sc)
            reviews.append({
                "ply": idx + 1,
                "move": uci_str,
                "san": san_str,
                "classification": "Good",
                "cp_loss": 0,
                "eval_cp": sc,
                "best_move": None
            })
        return {"reviews": reviews, "eval_history": eval_history, "engine_used": False}

    engine = None
    try:
        engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
        engine.configure({"Threads": 1, "Hash": 16})

        for idx, uci_str in enumerate(moves_uci):
            mv = chess.Move.from_uci(uci_str)
            if mv not in board.legal_moves:
                break

            mover_is_white = (board.turn == chess.WHITE)

            pre_info = engine.analyse(board, chess.engine.Limit(time=time_per_move))
            pre_pov = pre_info["score"].white() if "score" in pre_info else None
            best_mv_obj = pre_info.get("pv", [None])[0]
            best_move_uci = best_mv_obj.uci() if best_mv_obj else None

            if pre_pov is not None:
                raw_cp = pre_pov.score(mate_score=99999)
                best_cp_for_mover = (raw_cp if mover_is_white else -raw_cp) if raw_cp is not None else 0
            else:
                best_cp_for_mover = 0

            san_str = board.san(mv)
            board.push(mv)
            post_info = engine.analyse(board, chess.engine.Limit(time=time_per_move))
            post_white_cp = _eval_to_cp(post_info["score"]) if "score" in post_info else 0
            eval_history.append(post_white_cp)

            actual_cp_for_mover = post_white_cp if mover_is_white else -post_white_cp
            cp_loss = max(0, best_cp_for_mover - actual_cp_for_mover)

            is_book = (idx < 8 and cp_loss <= 35)
            label = _classify_move(cp_loss, is_book=is_book)

            reviews.append({
                "ply": idx + 1,
                "move": uci_str,
                "san": san_str,
                "classification": label,
                "cp_loss": cp_loss,
                "eval_cp": post_white_cp,
                "best_move": best_move_uci
            })

        return {"reviews": reviews, "eval_history": eval_history, "engine_used": True}
    finally:
        if engine is not None:
            try:
                engine.quit()
            except Exception:
                pass
