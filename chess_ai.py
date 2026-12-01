import chess
import math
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
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0
]

KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50
]

BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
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

KING_ENDGAME_PST = [
    -50,-40,-30,-20,-20,-30,-40,-50,
    -30,-20,-10,  0,  0,-10,-20,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-30,  0,  0,  0,  0,-30,-30,
    -50,-30,-30,-30,-30,-30,-30,-50
]

PST_MAP = {
    chess.PAWN: PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK: ROOK_PST,
    chess.QUEEN: QUEEN_PST,
    chess.KING: KING_PST
}

# Sách khai cuộc chuẩn đa nhánh theo chuỗi nước đi UCI từ đầu ván
OPENING_BOOK = {
    "": ["e2e4", "d2d4", "c2c4", "g1f3"],
    "e2e4": ["c7c5", "e7e5", "e7e6", "c7c6", "d7d6", "g8f6"],
    "d2d4": ["g8f6", "d7d5", "e7e6", "f7f5"],
    "c2c4": ["e7e5", "g8f6", "c7c5", "e7e6"],
    "g1f3": ["d7d5", "g8f6", "c7c5"],
    "e2e4 e7e5": ["g1f3", "f1c4", "b1c3"],
    "e2e4 e7e5 g1f3": ["b8c6", "g8f6"],
    "e2e4 e7e5 g1f3 b8c6": ["f1b5", "f1c4", "d2d4"],
    "e2e4 c7c5": ["g1f3", "b1c3", "c2c3"],
    "e2e4 c7c5 g1f3": ["d7d6", "b8c6", "e7e6"],
    "e2e4 e7e6": ["d2d4"],
    "e2e4 e7e6 d2d4": ["d7d5"],
    "e2e4 c7c6": ["d2d4"],
    "e2e4 c7c6 d2d4": ["d7d5"],
    "d2d4 d7d5": ["c2c4", "g1f3", "c1f4"],
    "d2d4 d7d5 c2c4": ["e7e6", "c7c6", "d5c4"],
    "d2d4 g8f6": ["c2c4", "g1f3", "c1f4"],
    "d2d4 g8f6 c2c4": ["e7e6", "g7g6", "c7c5"],
    "g1f3 d7d5": ["d2d4", "c2c4", "g2g3"],
    "g1f3 g8f6": ["c2c4", "d2d4", "g2g3"]
}


class SearchTimeout(Exception):
    pass


def get_book_move(board: chess.Board):
    history_key = " ".join(m.uci() for m in board.move_stack)
    candidates = OPENING_BOOK.get(history_key)
    if not candidates:
        return None
    legal = set(board.legal_moves)
    valid = [chess.Move.from_uci(u) for u in candidates if chess.Move.from_uci(u) in legal]
    if not valid:
        return None
    return rng.choice(valid)


def evaluate_board(board: chess.Board) -> int:
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
        return 0

    piece_map = board.piece_map()
    non_pawn_material = sum(
        PIECE_VALUES[p.piece_type]
        for p in piece_map.values()
        if p.piece_type not in (chess.PAWN, chess.KING)
    )
    is_endgame = non_pawn_material <= 2400

    score = 0
    white_bishops = 0
    black_bishops = 0

    for sq, piece in piece_map.items():
        val = PIECE_VALUES[piece.piece_type]
        if piece.piece_type == chess.KING and is_endgame:
            pst = KING_ENDGAME_PST
        else:
            pst = PST_MAP[piece.piece_type]

        if piece.color == chess.WHITE:
            if piece.piece_type == chess.BISHOP:
                white_bishops += 1
            score += val + pst[chess.square_mirror(sq)]
        else:
            if piece.piece_type == chess.BISHOP:
                black_bishops += 1
            score -= val + pst[sq]

    # Thưởng cặp tượng
    if white_bishops >= 2:
        score += 35
    if black_bishops >= 2:
        score -= 35

    return score


def order_moves(board: chess.Board, moves=None, tt_best_move=None):
    move_list = list(moves) if moves is not None else list(board.legal_moves)

    def move_priority(move):
        if tt_best_move is not None and move == tt_best_move:
            return 100000
        priority = 0
        if board.is_capture(move):
            victim = board.piece_at(move.to_square)
            attacker = board.piece_at(move.from_square)
            v_val = PIECE_VALUES[victim.piece_type] if victim else 100
            a_val = PIECE_VALUES[attacker.piece_type] if attacker else 100
            priority += 2000 + v_val * 10 - a_val
        if move.promotion:
            priority += 1800 + PIECE_VALUES.get(move.promotion, 0)
        if board.gives_check(move):
            priority += 300
        return priority

    move_list.sort(key=move_priority, reverse=True)
    return move_list


def quiescence(board: chess.Board, alpha: int, beta: int, maximizing: bool, deadline: float, q_depth: int = 0) -> int:
    if time.monotonic() > deadline:
        raise SearchTimeout()

    stand_pat = evaluate_board(board)
    if q_depth >= 4 or board.is_game_over():
        return stand_pat

    if maximizing:
        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat

        tactical_moves = [m for m in board.legal_moves if board.is_capture(m) or m.promotion]
        for move in order_moves(board, tactical_moves):
            board.push(move)
            score = quiescence(board, alpha, beta, False, deadline, q_depth + 1)
            board.pop()
            if score >= beta:
                return beta
            if score > alpha:
                alpha = score
        return alpha
    else:
        if stand_pat <= alpha:
            return alpha
        if stand_pat < beta:
            beta = stand_pat

        tactical_moves = [m for m in board.legal_moves if board.is_capture(m) or m.promotion]
        for move in order_moves(board, tactical_moves):
            board.push(move)
            score = quiescence(board, alpha, beta, True, deadline, q_depth + 1)
            board.pop()
            if score <= alpha:
                return alpha
            if score < beta:
                beta = score
        return beta


def minimax(board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool, deadline: float, use_quiescence: bool = True) -> int:
    if time.monotonic() > deadline:
        raise SearchTimeout()

    if board.is_game_over():
        return evaluate_board(board)

    if depth == 0:
        if use_quiescence:
            return quiescence(board, alpha, beta, maximizing, deadline, 0)
        return evaluate_board(board)

    moves = order_moves(board)
    if maximizing:
        max_eval = -100000
        for move in moves:
            board.push(move)
            ev = minimax(board, depth - 1, alpha, beta, False, deadline, use_quiescence)
            board.pop()
            if ev > max_eval:
                max_eval = ev
            if ev > alpha:
                alpha = ev
            if beta <= alpha:
                break
        return max_eval
    else:
        min_eval = 100000
        for move in moves:
            board.push(move)
            ev = minimax(board, depth - 1, alpha, beta, True, deadline, use_quiescence)
            board.pop()
            if ev < min_eval:
                min_eval = ev
            if ev < beta:
                beta = ev
            if beta <= alpha:
                break
        return min_eval


def _pick_weighted_candidate(candidates, maximizing: bool, spread: float):
    if not candidates:
        return None, 0
    best_score = max(s for _, s in candidates) if maximizing else min(s for _, s in candidates)
    if spread <= 0:
        best_ties = [item for item in candidates if item[1] == best_score]
        return rng.choice(best_ties)

    weights = []
    for _, s in candidates:
        diff = (best_score - s) if maximizing else (s - best_score)
        diff = max(0.0, min(diff, 1500.0))
        weights.append(math.exp(-diff / spread))

    total = sum(weights)
    if total <= 0 or math.isnan(total):
        return rng.choice(candidates)
    return rng.choices(candidates, weights=weights, k=1)[0]


def get_best_move(board: chess.Board, max_depth: int = 3, time_limit: float = 4.0, jitter: int = 0, spread: float = 0.0, use_quiescence: bool = True):
    legal_moves = order_moves(board)
    if not legal_moves:
        return None, evaluate_board(board)

    maximizing = (board.turn == chess.WHITE)
    deadline = time.monotonic() + time_limit

    candidates = []
    for move in legal_moves:
        board.push(move)
        ev = evaluate_board(board) + (rng.randint(-jitter, jitter) if jitter > 0 else 0)
        board.pop()
        candidates.append((move, ev))

    best_prev_move = None
    for current_depth in range(1, max_depth + 1):
        try:
            ordered = order_moves(board, legal_moves, tt_best_move=best_prev_move)
            round_candidates = []
            alpha = -100000
            beta = 100000

            for move in ordered:
                board.push(move)
                ev = minimax(board, current_depth - 1, alpha, beta, not maximizing, deadline, use_quiescence)
                board.pop()

                noisy_ev = ev + (rng.randint(-jitter, jitter) if jitter > 0 else 0)
                round_candidates.append((move, noisy_ev))

                if maximizing:
                    if ev > alpha:
                        alpha = ev
                else:
                    if ev < beta:
                        beta = ev

            if round_candidates:
                candidates = round_candidates
                best_item = max(candidates, key=lambda x: x[1]) if maximizing else min(candidates, key=lambda x: x[1])
                best_prev_move = best_item[0]
        except SearchTimeout:
            break

    return _pick_weighted_candidate(candidates, maximizing=maximizing, spread=spread)


def get_move_for_elo(board: chess.Board, elo: int):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, evaluate_board(board)

    # Từ 1200 Elo trở lên dùng sách khai cuộc chuẩn để không tự phá thế cờ đầu ván
    if elo >= 1200:
        book_mv = get_book_move(board)
        if book_mv is not None:
            board.push(book_mv)
            ev = evaluate_board(board)
            board.pop()
            return book_mv, ev

    if elo <= 400:
        if rng.random() < 0.65:
            mv = rng.choice(legal_moves)
            board.push(mv)
            ev = evaluate_board(board)
            board.pop()
            return mv, ev
        return get_best_move(board, max_depth=1, time_limit=1.0, jitter=75, spread=220.0, use_quiescence=False)

    elif elo <= 600:
        if rng.random() < 0.45:
            mv = rng.choice(legal_moves)
            board.push(mv)
            ev = evaluate_board(board)
            board.pop()
            return mv, ev
        return get_best_move(board, max_depth=1, time_limit=1.2, jitter=55, spread=160.0, use_quiescence=False)

    elif elo <= 800:
        if rng.random() < 0.25:
            mv = rng.choice(legal_moves)
            board.push(mv)
            ev = evaluate_board(board)
            board.pop()
            return mv, ev
        return get_best_move(board, max_depth=2, time_limit=1.5, jitter=35, spread=105.0, use_quiescence=False)

    elif elo <= 1000:
        if rng.random() < 0.12:
            mv = rng.choice(legal_moves)
            board.push(mv)
            ev = evaluate_board(board)
            board.pop()
            return mv, ev
        return get_best_move(board, max_depth=2, time_limit=2.0, jitter=22, spread=70.0, use_quiescence=True)

    elif elo <= 1200:
        return get_best_move(board, max_depth=2, time_limit=2.4, jitter=15, spread=45.0, use_quiescence=True)

    elif elo <= 1400:
        return get_best_move(board, max_depth=3, time_limit=3.0, jitter=10, spread=28.0, use_quiescence=True)

    elif elo <= 1600:
        return get_best_move(board, max_depth=3, time_limit=3.5, jitter=6, spread=16.0, use_quiescence=True)

    elif elo <= 1800:
        return get_best_move(board, max_depth=4, time_limit=4.2, jitter=2, spread=6.0, use_quiescence=True)

    else:  # 2000 Elo: đánh chuẩn xác, không nhiễu điểm, đa dạng nhờ sách khai cuộc
        return get_best_move(board, max_depth=5, time_limit=4.6, jitter=0, spread=0.0, use_quiescence=True)
