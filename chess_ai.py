import random
import chess

# Giá trị cơ bản của các quân cờ (centipawn)
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000
}

# Bảng điểm vị trí (Piece-Square Tables) theo góc nhìn quân Trắng (hàng 8 -> hàng 1)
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

KING_MID_PST = [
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
    chess.KING: KING_MID_PST
}

# Cấu hình hành vi theo từng mốc Elo (400 -> 2000)
ELO_CONFIGS = {
    400:  {"depth": 1, "blunder_chance": 0.45, "mistake_chance": 0.35, "top_k": 8},
    600:  {"depth": 1, "blunder_chance": 0.30, "mistake_chance": 0.35, "top_k": 6},
    800:  {"depth": 2, "blunder_chance": 0.20, "mistake_chance": 0.30, "top_k": 5},
    1000: {"depth": 2, "blunder_chance": 0.12, "mistake_chance": 0.25, "top_k": 4},
    1200: {"depth": 2, "blunder_chance": 0.06, "mistake_chance": 0.18, "top_k": 3},
    1400: {"depth": 3, "blunder_chance": 0.03, "mistake_chance": 0.12, "top_k": 3},
    1600: {"depth": 3, "blunder_chance": 0.01, "mistake_chance": 0.06, "top_k": 2},
    1800: {"depth": 4, "blunder_chance": 0.00, "mistake_chance": 0.03, "top_k": 2},
    2000: {"depth": 4, "blunder_chance": 0.00, "mistake_chance": 0.00, "top_k": 1},
}


def evaluate_board(board: chess.Board) -> int:
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
        return 0

    score = 0
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if not piece:
            continue
        base = PIECE_VALUES.get(piece.piece_type, 0)
        pst = PST_MAP.get(piece.piece_type)
        if pst:
            pst_idx = sq ^ 56 if piece.color == chess.WHITE else sq
            pos_val = pst[pst_idx]
        else:
            pos_val = 0

        total = base + pos_val
        if piece.color == chess.WHITE:
            score += total
        else:
            score -= total

    return score


def order_moves(board: chess.Board, moves):
    def move_priority(m):
        pri = 0
        if board.is_capture(m):
            victim = board.piece_at(m.to_square)
            attacker = board.piece_at(m.from_square)
            v_val = PIECE_VALUES.get(victim.piece_type, 100) if victim else 100
            a_val = PIECE_VALUES.get(attacker.piece_type, 100) if attacker else 100
            pri += 1000 + v_val * 10 - a_val
        if m.promotion:
            pri += 800
        if board.gives_check(m):
            pri += 250
        return pri

    return sorted(moves, key=move_priority, reverse=True)


def quiescence(board: chess.Board, alpha: int, beta: int, maximizing: bool, q_depth: int = 3) -> int:
    stand_pat = evaluate_board(board)
    if q_depth <= 0:
        return stand_pat

    if maximizing:
        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat
        for move in order_moves(board, [m for m in board.legal_moves if board.is_capture(m)]):
            board.push(move)
            score = quiescence(board, alpha, beta, False, q_depth - 1)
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
        for move in order_moves(board, [m for m in board.legal_moves if board.is_capture(m)]):
            board.push(move)
            score = quiescence(board, alpha, beta, True, q_depth - 1)
            board.pop()
            if score <= alpha:
                return alpha
            if score < beta:
                beta = score
        return beta


def minimax(board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool):
    if depth == 0 or board.is_game_over():
        return quiescence(board, alpha, beta, maximizing, 2), None

    legal_moves = order_moves(board, list(board.legal_moves))
    if not legal_moves:
        return evaluate_board(board), None

    best_move = legal_moves[0]
    if maximizing:
        max_eval = -10**9
        for move in legal_moves:
            board.push(move)
            ev, _ = minimax(board, depth - 1, alpha, beta, False)
            board.pop()
            if ev > max_eval:
                max_eval = ev
                best_move = move
            if ev > alpha:
                alpha = ev
            if beta <= alpha:
                break
        return max_eval, best_move
    else:
        min_eval = 10**9
        for move in legal_moves:
            board.push(move)
            ev, _ = minimax(board, depth - 1, alpha, beta, True)
            board.pop()
            if ev < min_eval:
                min_eval = ev
                best_move = move
            if ev < beta:
                beta = ev
            if beta <= alpha:
                break
        return min_eval, best_move


def get_best_move(board: chess.Board, depth: int = 3):
    maximizing = (board.turn == chess.WHITE)
    score, move = minimax(board, max(1, min(5, depth)), -10**9, 10**9, maximizing)
    if move is None:
        legal = list(board.legal_moves)
        move = legal[0] if legal else None
    return move, score


def get_move_for_elo(board: chess.Board, elo: int = 1200):
    nearest_elo = min(ELO_CONFIGS.keys(), key=lambda k: abs(k - int(elo)))
    cfg = ELO_CONFIGS[nearest_elo]
    maximizing = (board.turn == chess.WHITE)

    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, evaluate_board(board)

    scored_moves = []
    for move in order_moves(board, legal_moves):
        board.push(move)
        ev, _ = minimax(board, max(0, cfg["depth"] - 1), -10**9, 10**9, not maximizing)
        board.pop()
        scored_moves.append((ev, move))

    if maximizing:
        scored_moves.sort(key=lambda x: x[0], reverse=True)
    else:
        scored_moves.sort(key=lambda x: x[0])

    best_score, best_move = scored_moves[0]
    roll = random.random()

    if roll < cfg["blunder_chance"] and len(scored_moves) > 1:
        pool = scored_moves[max(1, len(scored_moves) // 2):]
        chosen_score, chosen_move = random.choice(pool)
        return chosen_move, chosen_score

    if roll < cfg["blunder_chance"] + cfg["mistake_chance"] and len(scored_moves) > 1:
        pool = scored_moves[1:min(len(scored_moves), cfg["top_k"] + 2)]
        chosen_score, chosen_move = random.choice(pool)
        return chosen_move, chosen_score

    top_pool = scored_moves[:min(len(scored_moves), cfg["top_k"])]
    chosen_score, chosen_move = top_pool[0] if len(top_pool) == 1 else random.choice(top_pool[:2])
    return chosen_move, chosen_score