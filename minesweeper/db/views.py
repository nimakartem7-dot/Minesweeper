import random

from django.shortcuts import render, redirect

from .models import Game


def create_board(rows, cols, mine_count):
    board = [[0 for _ in range(cols)] for _ in range(rows)]
    mines = random.sample(range(rows * cols), mine_count)

    for position in mines:
        row = position // cols
        col = position % cols

        board[row][col] = -1

    for row in range(rows):
        for col in range(cols):
            if board[row][col] == -1:
                continue

            count = 0

            for r in range(max(0, row - 1), min(rows, row + 2)):
                for c in range(max(0, col - 1), min(cols, col + 2)):
                    if board[r][c] == -1:
                        count += 1

            board[row][col] = count

    return board


def reveal_cells(board, revealed, row, col):
    rows = len(board)
    cols = len(board[0])
    revealed_set = {tuple(cell) for cell in revealed}
    cells_to_check = [(row, col)]

    while cells_to_check:
        current_row, current_col = cells_to_check.pop()

        if not (0 <= current_row < rows and 0 <= current_col < cols):
            continue

        if board[current_row][current_col] == -1:
            continue

        if (current_row, current_col) in revealed_set:
            continue

        revealed_set.add((current_row, current_col))

        if board[current_row][current_col] == 0:
            for r in range(max(0, current_row - 1), min(rows, current_row + 2)):
                for c in range(max(0, current_col - 1), min(cols, current_col + 2)):
                    if (r, c) not in revealed_set:
                        cells_to_check.append((r, c))

    return [[row, col] for row, col in revealed_set]


def start_new_board(game, rows, cols, mine_count):
    board = create_board(rows, cols, mine_count)
    safe_cells = []

    for row in range(len(board)):
        for col in range(len(board[0])):
            if board[row][col] == 0:
                safe_cells.append((row, col))

    start_row, start_col = random.choice(safe_cells)
    revealed = reveal_cells(board,[],start_row,start_col)

    game.board = board
    game.revealed = revealed
    game.flags = []
    game.game_over = False
    game.game_won = False
    game.flag_mode = False

    game.save()


def create_game(rows, cols, mine_count):
    board = create_board(rows, cols, mine_count)
    safe_cells = []

    for row in range(len(board)):
        for col in range(len(board[0])):
            if board[row][col] != -1:
                safe_cells.append((row, col))

    start_row, start_col = random.choice(safe_cells)
    revealed = reveal_cells(board, [], start_row, start_col)

    return Game.objects.create(
        board = board, revealed = revealed, flags = [], game_over = False, game_won = False, flag_mode = False
    )


def game_view(request):
    game = Game.objects.order_by('-updated_at').first()

    if game is None:
        game = create_game(10, 10, 15)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'new_game':
            try:
                rows = int(request.POST.get('rows', 10))
                cols = int(request.POST.get('cols', 10))
                mine_count = int(request.POST.get('mine_count', 15))

                if (rows <= 5 or cols <= 5 or mine_count <= 0):
                    raise ValueError

                if rows * cols <= mine_count:
                    raise ValueError

            except (ValueError, TypeError):
                return redirect('minesweeper:game')

            start_new_board(game, rows, cols, mine_count)
            return redirect('minesweeper:game')

        if action == 'restart':
            rows = len(game.board)
            cols = len(game.board[0])

            mine_count = sum(row.count(-1) for row in game.board)
            start_new_board(game, rows, cols, mine_count)

            return redirect('minesweeper:game')

        if action == 'toggle_flag_mode':
            if not game.game_over and not game.game_won:
                game.flag_mode = not game.flag_mode
                game.save()

            return redirect('minesweeper:game')

        if not game.game_over and not game.game_won:
            cell = request.POST.get('cell', '')

            try:
                row, col = map(int, cell.split(','))
            except (ValueError, TypeError):
                return redirect('minesweeper:game')

            board = game.board

            if not (0 <= row < len(board) and 0 <= col < len(board[0])):
                return redirect('minesweeper:game')

            selected_cell = [row, col]

            if game.flag_mode:
                if selected_cell in game.flags:
                    game.flags.remove(selected_cell)
                elif selected_cell not in game.revealed:
                    game.flags.append(selected_cell)

                mine_positions = []

                for r in range(len(board)):
                    for c in range(len(board[0])):
                        if board[r][c] == -1:
                            mine_positions.append([r, c])

                if set(map(tuple, game.flags)) == set(map(tuple, mine_positions)):
                    game.game_won = True
                    game.flag_mode = False
            else:
                if selected_cell not in game.revealed and selected_cell not in game.flags:
                    if board[row][col] == -1:
                        game.game_over = True
                    else:
                        game.revealed = reveal_cells(board, game.revealed, row, col)

            game.save()

        return redirect('minesweeper:game')

    display_board = []

    for row_index, row in enumerate(game.board):
        display_row = []

        for col_index, value in enumerate(row):
            display_row.append({
                'row': row_index,
                'col': col_index,
                'value': value,
                'revealed': [row_index, col_index] in game.revealed,
                'flagged': [row_index, col_index] in game.flags
            })

        display_board.append(display_row)

    flag_count = len(game.flags)
    mine_count = sum(row.count(-1) for row in game.board)

    return render(request, 'game/game.html', {
        'board': display_board,
        'game_over': game.game_over,
        'game_won': game.game_won,
        'flag_mode': game.flag_mode,
        'flag_count': flag_count,
        'mine_count': mine_count,
        'rows': len(game.board),
        'cols': len(game.board[0]),
    })
