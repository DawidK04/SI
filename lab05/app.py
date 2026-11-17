import math

class TicTacToe:
    def __init__(self, size=3, max_depth=None, human_symbol='X', ai_symbol='O'):
        self.size = size
        self.max_depth = max_depth if max_depth is not None else (3 if size == 3 else 4)
        self.human_symbol = human_symbol
        self.ai_symbol = ai_symbol
        self.board = [[' ' for _ in range(size)] for _ in range(size)]

    def print_board(self):
        line_length = 4 * self.size - 1
        print("\n" + "-" * line_length)
        for r in range(self.size):
            row_str = " | ".join(self.board[r])
            print(f" {row_str} ")
            if r < self.size - 1:
                print("-" * line_length)
        print("-" * line_length + "\n")

    def is_winner(self, symbol):
        for i in range(self.size):
            if all(self.board[i][j] == symbol for j in range(self.size)):
                return True
            if all(self.board[j][i] == symbol for j in range(self.size)):
                return True
        
        if all(self.board[i][i] == symbol for i in range(self.size)):
            return True
        if all(self.board[i][self.size - 1 - i] == symbol for i in range(self.size)):
            return True
            
        return False

    def is_full(self):
        return all(cell != ' ' for row in self.board for cell in row)

    def get_empty_cells(self):
        return [(r, c) for r in range(self.size) for c in range(self.size) if self.board[r][c] == ' ']

    def evaluate_board(self):
        score = 0
        for i in range(self.size):
            row = self.board[i]
            score += self._score_line(row)
            col = [self.board[r][i] for r in range(self.size)]
            score += self._score_line(col)
        
        diag1 = [self.board[i][i] for i in range(self.size)]
        diag2 = [self.board[i][self.size - 1 - i] for i in range(self.size)]
        score += self._score_line(diag1)
        score += self._score_line(diag2)
        
        return score

    def _score_line(self, line):
        ai_count = line.count(self.ai_symbol)
        human_count = line.count(self.human_symbol)
        
        if ai_count > 0 and human_count == 0:
            return 10 ** (ai_count - 1)
        elif human_count > 0 and ai_count == 0:
            return -(10 ** (human_count - 1))
        return 0

    def minimax(self, depth, is_maximizing, alpha, beta):
        if self.is_winner(self.ai_symbol):
            return 1000 + depth
        if self.is_winner(self.human_symbol):
            return -1000 - depth
        if self.is_full() or depth == 0:
            return self.evaluate_board()

        if is_maximizing:
            max_eval = -math.inf
            for (r, c) in self.get_empty_cells():
                self.board[r][c] = self.ai_symbol
                eval = self.minimax(depth - 1, False, alpha, beta)
                self.board[r][c] = ' '
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = math.inf
            for (r, c) in self.get_empty_cells():
                self.board[r][c] = self.human_symbol
                eval = self.minimax(depth - 1, True, alpha, beta)
                self.board[r][c] = ' '
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha:
                    break
            return min_eval

    def find_best_move(self):
        best_val = -math.inf
        best_move = None
        alpha = -math.inf
        beta = math.inf

        for (r, c) in self.get_empty_cells():
            self.board[r][c] = self.ai_symbol
            move_val = self.minimax(self.max_depth - 1, False, alpha, beta)
            self.board[r][c] = ' '
            if move_val > best_val:
                best_val = move_val
                best_move = (r, c)

        return best_move

    def play(self):
        print("=== GRA KÓŁKO I KRZYŻYK ===")
        
        try:
            self.size = int(input("Podaj rozmiar planszy (np. 3 dla 3x3): ") or 3)
        except ValueError:
            self.size = 3
        self.board = [[' ' for _ in range(self.size)] for _ in range(self.size)]

        default_depth = 3 if self.size > 3 else 9
        try:
            self.max_depth = int(input(f"Podaj maksymalną głębokość minimax (zalecana {default_depth}): ") or default_depth)
        except ValueError:
            self.max_depth = default_depth

        first = input("Kto zaczyna? wpisz 'u' (użytkownik) lub 'k' (komputer): ").strip().lower()
        turn = 'AI' if first == 'k' else 'Human'

        print(f"\nZaczynamy! Ty grasz jako '{self.human_symbol}', komputer jako '{self.ai_symbol}'.")
        
        while True:
            self.print_board()

            if self.is_winner(self.human_symbol):
                print("Gratulacje! Wygrałeś!")
                break
            if self.is_winner(self.ai_symbol):
                print("Komputer wygrał! Spróbuj ponownie.")
                break
            if self.is_full():
                print("Remis!")
                break

            if turn == 'Human':
                try:
                    move_input = input(f"Twój ruch (wiersz i kolumna od 0 do {self.size-1}, np. '0 1'): ")
                    r, c = map(int, move_input.split())
                    if 0 <= r < self.size and 0 <= c < self.size and self.board[r][c] == ' ':
                        self.board[r][c] = self.human_symbol
                        turn = 'AI'
                    else:
                        print("Nieprawidłowy ruch! Pole jest zajęte lub poza planszą.")
                except (ValueError, IndexError):
                    print("Błędny format. Wpisz dwie cyfry oddzielone spacją, np. '1 2'.")
            else:
                print("Komputer myśli...")
                move = self.find_best_move()
                if move:
                    self.board[move[0]][move[1]] = self.ai_symbol
                turn = 'Human'

if __name__ == "__main__":
    game = TicTacToe()
    game.play()
