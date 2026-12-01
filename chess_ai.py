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

PST_MAP = {
    chess.PAWN: PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK: ROOK_PST,
    chess.QUEEN: QUEEN_PST,
    chess.KING: KING_PST
}

BOT_STYLES = {
    400:  {"random_prob": 0.72, "spread": 260.0, "jitter": 95, "aggression": 0.8},
    600:  {"random_prob": 0.52, "spread": 180.0, "jitter": 70, "aggression": 1.0},
    800:  {"random_prob": 0.34, "spread": 125.0, "jitter": 50, "aggression": 1.25},
    1000: {"random_prob": 0.18, "spread": 85.0,  "jitter": 35, "aggression": 1.05},
    1200: {"random_prob": 0.08, "spread": 55.0,  "jitter": 24, "aggression": 1.15},
    1400: {"random_prob": 0.03, "spread": 38.0,  "jitter": 16, "aggression": 1.35},
    1600: {"random_prob": 0.00, "spread": 28.0,  "jitter": 11, "aggression": 1.20},
    1800: {"random_prob": 0.00, "spread": 20.0,  "jitter": 7,  "aggression": 1.30},
    2000: {"random_prob": 0.00, "spread": 14.0,  "jitter": 4,  "aggression": 1.15}
}


class SearchTimeout(Exception):
    pass


def get_bot_style(elo: int):
    closest_key = min(BOT_STYLES.keys(), key=lambda k: abs(k - elo))
    return BOT_STYLES[closest_key]


def evaluate_board(board: chess.Board, aggression: float = 1.0) -> int:
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
        return 0

    score = 0
    for sq, piece in board.piece_map().items():
        val = PIECE_VALUES[piece.piece_type]
        pst = PST_MAP[piece.piece_type]
        if piece.color == chess.WHITE:
            mirror_sq = chess.square_mirror(sq)
            positional = int(pst[mirror_sq] * aggression)
            score += val + positional
        else:
            positional = int(pst[sq] * aggression)
            score -= val + positional
    return score


def order_moves(board: chess.Board, moves=None):
    move_list = list(moves) if moves is not None else list(board.legal_moves)

    def move_priority(move):
        priority = 0
        if board.is_capture(move):
            victim = board.piece_at(move.to_square)
            attacker = board.piece_at(move.from_square)
            v_val = PIECE_VALUES[victim.piece_type] if victim else 100
            a_val = PIECE_VALUES[attacker.piece_type] if attacker else 100
            priority += 1000 + v_val - (a_val // 10)
        if move.promotion:
            priority += 800
        if board.gives_check(move):
            priority += 250
        # Thêm chút ngẫu nhiên nhỏ cho các nước đồng hạng để không cố định thứ tự duyệt
        priority += rng.randint(0, 12)
        return priority

    move_list.sort(key=move_priority, reverse=True)
    return move_list


def minimax(board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool, deadline: float, aggression: float) -> int:
    if time.monotonic() > deadline:
        raise SearchTimeout()

    if depth == 0 or board.is_game_over():
        return evaluate_board(board, aggression=aggression)

    moves = order_moves(board)
    if maximizing:
        max_eval = -100000
        for move in moves:
            board.push(move)
            ev = minimax(board, depth - 1, alpha, beta, False, deadline, aggression)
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
            ev = minimax(board, depth - 1, alpha, beta, True, deadline, aggression)
            board.pop()
            if ev < min_eval:
                min_eval = ev
            if ev < beta:
                beta = ev
            if beta <= alpha:
                break
        return min_eval


def weighted_choice_from_scores(scored_moves, maximizing: bool, spread: float):
    if not scored_moves:
        return None, 0

    best_score = max(s for _, s in scored_moves) if maximizing else min(s for _, s in scored_moves)

    # Quy đổi chênh lệch so với nước tốt nhất thành trọng số xác suất (tránh overflow với số lớn)
    weights = []
    for move, score in scored_moves:
        loss = (best_score - score) if maximizing else (score - best_score)
        loss = max(0.0, min(loss, 2000.0))
        w = math.exp(-loss / max(spread, 1.0))
        weights.append(w)

    total_w = sum(weights)
    if total_w <= 0 or math.isnan(total_w):
        chosen_move, chosen_score = rng.choice(scored_moves)
        return chosen_move, chosen_score

    chosen_move, chosen_score = rng.choices(scored_moves, weights=weights, k=1)[0]
    return chosen_move, chosen_score


def search_candidate_moves(board: chess.Board, max_depth: int, time_limit: float, jitter: int, aggression: float):
    legal_moves = order_moves(board)
    if not legal_moves:
        return [], evaluate_board(board, aggression=aggression)

    maximizing = (board.turn == chess.WHITE)
    deadline = time.monotonic() + time_limit

    # Khởi tạo điểm cơ sở ở depth 1 để luôn có danh sách nước hợp lệ nếu hết giờ sớm
    scored_moves = []
    for move in legal_moves:
        board.push(move)
        ev = evaluate_board(board, aggression=aggression) + rng.randint(-jitter, jitter)
        board.pop()
        scored_moves.append((move, ev))

    for current_depth in range(1, max_depth + 1):
        try:
            current_round_scores = []
            alpha = -100000
            beta = 100000

            for move in legal_moves:
                board.push(move)
                ev = minimax(board, current_depth - 1, alpha, beta, not maximizing, deadline, aggression)
                board.pop()

                noisy_ev = ev + rng.randint(-jitter, jitter)
                current_round_scores.append((move, noisy_ev))

                if maximizing:
                    if ev > alpha:
                        alpha = ev
                else:
                    if ev < beta:
                        beta = ev

            if current_round_scores:
                scored_moves = current_round_scores
        except SearchTimeout:
            break

    return scored_moves, evaluate_board(board, aggression=aggression)


def get_best_move(board: chess.Board, max_depth: int = 3, time_limit: float = 4.0):
    scored_moves, fallback_eval = search_candidate_moves(
        board,
        max_depth=max_depth,
        time_limit=time_limit,
        jitter=10,
        aggression=1.15
    )
    if not scored_moves:
        return None, fallback_eval

    maximizing = (board.turn == chess.WHITE)
    chosen_move, chosen_score = weighted_choice_from_scores(scored_moves, maximizing=maximizing, spread=22.0)
    return chosen_move, chosen_score


def get_move_for_elo(board: chess.Board, elo: int):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, evaluate_board(board)

    style = get_bot_style(elo)
    maximizing = (board.turn == chess.WHITE)

    if rng.random() < style["random_prob"]:
        mv = rng.choice(legal_moves)
        board.push(mv)
        ev = evaluate_board(board, aggression=style["aggression"])
        board.pop()
        return mv, ev

    if elo <= 600:
        depth, budget = 1, 1.0
    elif elo <= 1000:
        depth, budget = 2, 1.6
    elif elo <= 1400:
        depth, budget = 2, 2.4
    elif elo <= 1800:
        depth, budget = 3, 3.4
    else:
        depth, budget = 3, 4.2

    scored_moves, fallback_eval = search_candidate_moves(
        board,
        max_depth=depth,
        time_limit=budget,
        jitter=style["jitter"],
        aggression=style["aggression"]
    )
    if not scored_moves:
        return None, fallback_eval

    chosen_move, chosen_score = weighted_choice_from_scores(
        scored_moves,
        maximizing=maximizing,
        spread=style["spread"]
    )
    return chosen_move, chosen_score
