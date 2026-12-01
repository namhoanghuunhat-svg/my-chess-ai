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
    """
    Phân tích từng nước đi trong danh sách UCI.
    Trả về danh sách kết quả cho từng nước và đường đánh giá (eval_cp) theo lượt.
    """
    board = chess.Board()
    reviews = []
    eval_history = [0]

    if not STOCKFISH_PATH:
        for idx, uci_str in enumerate(moves_uci):
            mv = chess.Move.from_uci(uci_str)
            if mv not in board.legal_moves:
                break
            board.push(mv)
            sc = _evaluate_position(board)
            eval_history.append(sc)
            reviews.append({
                "ply": idx + 1,
                "move": uci_str,
                "san": board.peek().uci(),
                "classification": "Good",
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

            # Điểm tốt nhất trước khi đi (từ góc nhìn người sắp đi)
            pre_info = engine.analyse(board, chess.engine.Limit(time=time_per_move))
            pre_pov = pre_info["score"].white() if "score" in pre_info else None
            best_mv_obj = pre_info.get("pv", [None])[0]
            best_move_uci = best_mv_obj.uci() if best_mv_obj else None

            if pre_pov is not None:
                best_cp_for_mover = pre_pov.score(mate_score=99999) if mover_is_white else -pre_pov.score(mate_score=99999)
                best_cp_for_mover = best_cp_for_mover if best_cp_for_mover is not None else 0
            else:
                best_cp_for_mover = 0

            # Thực hiện nước đi thực tế rồi đánh giá thế cờ sau đó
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
