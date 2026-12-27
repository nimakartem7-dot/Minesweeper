import random
from datetime import timedelta

from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

from .models import Game, Profile, Challenge

challenge_config = {
    'easy': {'rows': 8, 'cols': 8, 'mines': 10, 'time': 300, 'xp': 35},
    'medium': {'rows': 12, 'cols': 12, 'mines': 25, 'time': 180, 'xp': 75},
    'hard': {'rows': 16, 'cols': 16, 'mines': 40, 'time': 90, 'xp': 150},
}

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


def is_board_solvable(board, revealed):
    rows = len(board)
    cols = len(board[0])

    mine_count = sum(row.count(-1) for row in board)
    revealed_set = {tuple(cell) for cell in revealed}
    known_mines = set()
    known_safe = set()

    while True:
        changed = False
        constraints = []

        for row, col in revealed_set:
            number = board[row][col]

            if number == 0:
                continue

            unknown = set()

            for r in range(max(0, row - 1), min(rows, row + 2)):
                for c in range(max(0, col - 1), min(cols, col + 2)):
                    if (r, c) in revealed_set or (r, c) in known_mines:
                        continue

                    if board[r][c] != -1 and (r, c) in known_safe:
                        continue

                    if board[r][c] == -1 and (r, c) in known_mines:
                        continue

                    if (r, c) not in known_safe:
                        unknown.add((r, c))

            remaining = number - sum(1 for r, c in known_mines if abs(r - row) <= 1 and abs(c - col) <= 1)
            if remaining < 0 or remaining > len(unknown):
                return False

            if unknown:
                constraints.append((unknown, remaining))

        for cells, mines in constraints:
            if mines == 0:
                for cell in cells:
                    if cell not in known_safe:
                        known_safe.add(cell)
                        changed = True
            elif mines == len(cells):
                for cell in cells:
                    if cell not in known_mines:
                        known_mines.add(cell)
                        changed = True

        for i, (cells_a, mines_a) in enumerate(constraints):
            for cells_b, mines_b in constraints[i + 1:]:
                if cells_a < cells_b:
                    difference = cells_b - cells_a
                    remaining = mines_b - mines_a
                elif cells_b < cells_a:
                    difference = cells_a - cells_b
                    remaining = mines_a - mines_b
                else:
                    continue

                if remaining < 0 or remaining > len(difference):
                    return False

                if remaining == 0:
                    for cell in difference:
                        if cell not in known_safe:
                            known_safe.add(cell)
                            changed = True
                elif remaining == len(difference):
                    for cell in difference:
                        if cell not in known_mines:
                            known_mines.add(cell)
                            changed = True

        safe_to_reveal = [cell for cell in known_safe if cell not in revealed_set]

        for row, col in safe_to_reveal:
            revealed_set = {
                tuple(cell) for cell in reveal_cells(board, list(revealed_set), row, col)
            }

            changed = True

        if changed:
            continue

        return len(known_mines) == mine_count


def create_solvable_board(rows, cols, mine_count):
    if mine_count >= rows * cols * 0.30:
        raise ValueError("Too many mines for a solvable board.")

    for attempt in range(5000):
        board = create_board(rows, cols, mine_count)
        safe_cells = []

        for row in range(rows):
            for col in range(cols):
                if board[row][col] == 0:
                    safe_cells.append((row, col))

        if not safe_cells:
            continue

        start_row, start_col = random.choice(safe_cells)
        revealed = reveal_cells(board,[], start_row, start_col)

        if is_board_solvable(board, revealed):
            return board, revealed

    raise ValueError("Couldn't generate a logically solvable board")


def start_new_board(game, rows, cols, mine_count):
    board, revealed = create_solvable_board(rows, cols, mine_count)
    safe_cells = []

    game.board = board
    game.revealed = revealed
    game.flags = []
    game.game_over = False
    game.game_won = False
    game.flag_mode = False

    game.save()


def create_game(user, rows, cols, mine_count):
    board, revealed = create_solvable_board(rows, cols, mine_count)

    return Game.objects.create(
        user = user, board = board, revealed = revealed, flags = [], game_over = False, game_won = False, flag_mode = False
    )


def award_xp(profile, amount):
    profile.xp += amount

    while profile.xp >= 100 + (profile.level - 1) * 50:
        xp_required = 100 + (profile.level - 1) * 50

        profile.xp -= xp_required
        profile.level += 1

    profile.save()


@login_required
def game_view(request):
    game = Game.objects.filter(user = request.user).order_by('-updated_at').first()

    if game is None:
        game = create_game(request.user, 10, 10, 15)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'new_game':
            try:
                rows = int(request.POST.get('rows', 10))
                cols = int(request.POST.get('cols', 10))
                mine_count = int(request.POST.get('mine_count', 15))

                if (rows < 5 or cols < 5 or mine_count <= 0):
                    raise ValueError

                if rows * cols <= mine_count:
                    raise ValueError

            except (ValueError, TypeError):
                return redirect('minesweeper:game')

            try:
                start_new_board(game, rows, cols, mine_count)
            except ValueError:
                return redirect('minesweeper:game')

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
            profile = Profile.objects.get(user = request.user)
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

                    profile.cells_flagged += 1

                mine_positions = []

                for r in range(len(board)):
                    for c in range(len(board[0])):
                        if board[r][c] == -1:
                            mine_positions.append([r, c])

                if set(map(tuple, game.flags)) == set(map(tuple, mine_positions)):
                    game.game_won = True
                    game.flag_mode = False

                    profile.total_games += 1
                    profile.games_won += 1

                    profile.current_winstreak += 1
                    if profile.current_winstreak > profile.highest_winstreak:
                        profile.highest_winstreak =  profile.current_winstreak
            else:
                if selected_cell not in game.revealed and selected_cell not in game.flags:
                    if board[row][col] == -1:
                        game.game_over = True

                        profile.total_games += 1
                        profile.games_lost += 1
                        profile.current_winstreak = 0
                    else:
                        game.revealed = reveal_cells(board, game.revealed, row, col)

                        profile.cells_revealed += 1

            game.save()
            profile.save()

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

    return render(request, 'game.html', {
        'board': display_board,
        'game_over': game.game_over,
        'game_won': game.game_won,
        'flag_mode': game.flag_mode,
        'flag_count': flag_count,
        'mine_count': mine_count,
        'rows': len(game.board),
        'cols': len(game.board[0]),
    })

@login_required
def profile_view(request):
    profile, created = Profile.objects.get_or_create(user = request.user)

    win_percentage = 0
    if profile.total_games > 0:
        win_percentage = round(profile.games_won / profile.total_games * 100)

    loss_percentage = 100 - win_percentage

    xp_required = 100 + (profile.level - 1) * 50
    xp_percentage = round(profile.xp / xp_required * 100)

    return render(request, 'profile.html', {
        'profile': profile,
        'win_percentage': win_percentage,
        'loss_percentage': loss_percentage,
        'xp_required': xp_required,
        'xp_percentage': xp_percentage,
    })


@login_required
def challenge_view(request):
    profile, created = Profile.objects.get_or_create(user = request.user)
    challenge = Challenge.objects.filter(user = request.user, status = 'active').first()

    error = None

    if challenge:
        elapsed = (timezone.now() - challenge.started_at).total_seconds()
        remaining_seconds = max(0, challenge.duration_seconds - int(elapsed))

        if remaining_seconds <= 0:
            challenge.status = 'failed'
            challenge.finished_at = timezone.now()
            challenge.save()

            challenge = None

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'start_challenge' and challenge is None:
            difficulty = request.POST.get('difficulty')

            if difficulty not in challenge_config:
                return redirect('minesweeper:challenges')

            config = challenge_config[difficulty]

            try:
                board, revealed = create_solvable_board(config['rows'], config['cols'], config['mines'])

                Challenge.objects.create(
                    user = request.user,
                    difficulty = difficulty,
                    board = board,
                    revealed = revealed,
                    flags = [],
                    duration_seconds = config['time'],
                    xp_reward = config['xp'],
                    started_at = timezone.now()
                )
            except ValueError:
                error = 'Could not generate a suitable challenge.'

            return redirect('minesweeper:challenges')

        if challenge is None:
            return redirect('minesweeper:challenges')

        if action == 'quit_challenge':
            challenge.status = 'quit'
            challenge.finished_at = timezone.now()
            challenge.save()

            return redirect('minesweeper:challenges')

        if action == 'toggle_flag_mode':
            challenge.flag_mode = not challenge.flag_mode
            challenge.save()

            return redirect('minesweeper:challenges')

        if action == 'select_cell':
            cell = request.POST.get('cell', '')

            try:
                row, col = map(int, cell.split(','))
            except (ValueError, TypeError):
                return redirect('minesweeper:challenges')

            board = challenge.board

            if not (0 <= row < len(board) and 0 <= col < len(board[0])):
                return redirect('minesweeper:challenges')

            selected_cell = [row, col]

            if (selected_cell in challenge.revealed or challenge.status != 'active'):
                return redirect('minesweeper:challenges')

            if challenge.flag_mode:
                if selected_cell in challenge.flags:
                    challenge.flags.remove(selected_cell)
                else:
                    challenge.flags.append(selected_cell)
            elif selected_cell not in challenge.flags:
                if board[row][col] == -1:
                    challenge.status = 'failed'
                    challenge.finished_at = timezone.now()
                else:
                    challenge.revealed = reveal_cells(board, challenge.revealed, row, col)

            mine_positions = []

            for r in range(len(board)):
                for c in range(len(board[0])):
                    if board[r][c] == -1:
                        mine_positions.append([r, c])

            if (set(map(tuple, challenge.flags)) == set(map(tuple, mine_positions))):
                challenge.status = 'completed'
                challenge.finished_at = timezone.now()

                award_xp(profile, challenge.xp_reward)

            challenge.save()
            return redirect('minesweeper:challenges')

    remaining_seconds = 0

    if challenge:
        elapsed = (timezone.now() - challenge.started_at).total_seconds()
        remaining_seconds = max(0, challenge.duration_seconds - int(elapsed))

    display_board = []

    if challenge:
        for row_index, row in enumerate(challenge.board):
            display_row = []

            for col_index, value in enumerate(row):
                display_row.append({
                    'row': row_index,
                    'col': col_index,
                    'value': value,
                    'revealed': [row_index, col_index] in challenge.revealed,
                    'flagged': [row_index, col_index] in challenge.flags
                })

            display_board.append(display_row)

    latest_challenge = Challenge.objects.filter(user=request.user).order_by('-created_at').first()

    return render(request, 'challenges.html', {
        'challenge': challenge,
        'board': display_board,
        'remaining_seconds': remaining_seconds,
        'flag_count': len(challenge.flags) if challenge else 0,
        'mine_count': (sum(row.count(-1) for row in challenge.board) if challenge else 0),
        'latest_challenge': latest_challenge,
        'error': error,
    })
