import chess
import random
import time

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


class SearchTimeout(Exception):
    pass


def evaluate_board(board: chess.Board) -> int:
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
            score += val + pst[mirror_sq]
        else:
            score -= val + pst[sq]
    return score


def order_moves(board: chess.Board):
    moves = list(board.legal_moves)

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
        return priority

    moves.sort(key=move_priority, reverse=True)
    return moves


def minimax(board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool, deadline: float) -> int:
    if time.monotonic() > deadline:
        raise SearchTimeout()

    if depth == 0 or board.is_game_over():
        return evaluate_board(board)

    moves = order_moves(board)
    if maximizing:
        max_eval = -100000
        for move in moves:
            board.push(move)
            ev = minimax(board, depth - 1, alpha, beta, False, deadline)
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
            ev = minimax(board, depth - 1, alpha, beta, True, deadline)
            board.pop()
            if ev < min_eval:
                min_eval = ev
            if ev < beta:
                beta = ev
            if beta <= alpha:
                break
        return min_eval


def get_best_move(board: chess.Board, max_depth: int = 3, time_limit: float = 4.0):
    legal_moves = order_moves(board)
    if not legal_moves:
        return None, evaluate_board(board)

    # Khai cuộc nhanh ở 2 nước đầu tiên để phản hồi tức thì trên server miễn phí
    if board.fullmove_number == 1 and board.turn == chess.WHITE:
        opening_uci = random.choice(["e2e4", "d2d4", "c2c4", "g1f3"])
        mv = chess.Move.from_uci(opening_uci)
        if mv in legal_moves:
            return mv, 25

    maximizing = (board.turn == chess.WHITE)
    best_move = legal_moves[0]
    best_eval = evaluate_board(board)
    deadline = time.monotonic() + time_limit

    # Iterative deepening: tính từ depth 1 tăng dần, hết giờ thì trả kết quả tốt nhất đã tính xong
    for current_depth in range(1, max_depth + 1):
        try:
            iter_best_move = best_move
            iter_best_eval = -100000 if maximizing else 100000
            alpha = -100000
            beta = 100000

            for move in legal_moves:
                board.push(move)
                ev = minimax(board, current_depth - 1, alpha, beta, not maximizing, deadline)
                board.pop()

                if maximizing:
                    if ev > iter_best_eval:
                        iter_best_eval = ev
                        iter_best_move = move
                    if ev > alpha:
                        alpha = ev
                else:
                    if ev < iter_best_eval:
                        iter_best_eval = ev
                        iter_best_move = move
                    if ev < beta:
                        beta = ev

            best_move = iter_best_move
            best_eval = iter_best_eval
        except SearchTimeout:
            break

    return best_move, best_eval


def get_move_for_elo(board: chess.Board, elo: int):
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, evaluate_board(board)

    if elo <= 400:
        if random.random() < 0.65:
            mv = random.choice(legal_moves)
            board.push(mv)
            ev = evaluate_board(board)
            board.pop()
            return mv, ev
        return get_best_move(board, max_depth=1, time_limit=1.0)

    elif elo <= 600:
        if random.random() < 0.45:
            mv = random.choice(legal_moves)
            board.push(mv)
            ev = evaluate_board(board)
            board.pop()
            return mv, ev
        return get_best_move(board, max_depth=1, time_limit=1.2)

    elif elo <= 800:
        if random.random() < 0.28:
            mv = random.choice(legal_moves)
            board.push(mv)
            ev = evaluate_board(board)
            board.pop()
            return mv, ev
        return get_best_move(board, max_depth=2, time_limit=1.5)

    elif elo <= 1000:
        if random.random() < 0.15:
            mv = random.choice(legal_moves)
            board.push(mv)
            ev = evaluate_board(board)
            board.pop()
            return mv, ev
        return get_best_move(board, max_depth=2, time_limit=2.0)

    elif elo <= 1200:
        return get_best_move(board, max_depth=2, time_limit=2.5)

    elif elo <= 1400:
        return get_best_move(board, max_depth=3, time_limit=3.0)

    elif elo <= 1600:
        return get_best_move(board, max_depth=3, time_limit=3.5)

    elif elo <= 1800:
        return get_best_move(board, max_depth=3, time_limit=4.0)

    else:  # 2000 Elo
        return get_best_move(board, max_depth=4, time_limit=4.5)
