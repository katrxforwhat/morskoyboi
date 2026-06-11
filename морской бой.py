import tkinter as tk
import random
import json
import os
from tkinter import messagebox

CELL_SIZE = 30
GRID_SIZE = 10
OFFSET_X_PLAYER = 50
OFFSET_X_ENEMY = 400
OFFSET_Y = 70

SHIP_SIZES = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]
SAVE_FILE = "battleship_save.json"


class Board:
    def __init__(self):
        self.matrix = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
        self.ships = []
        self.place_ships_randomly()

    def place_ships_randomly(self):
        for size in SHIP_SIZES:
            placed = False
            while not placed:
                direction = random.choice(['H', 'V'])
                if direction == 'H':
                    row = random.randint(0, GRID_SIZE - 1)
                    col = random.randint(0, GRID_SIZE - size)
                    coords = [(row, col + i) for i in range(size)]
                else:
                    row = random.randint(0, GRID_SIZE - size)
                    col = random.randint(0, GRID_SIZE - 1)
                    coords = [(row + i, col) for i in range(size)]

                if self.can_place(coords):
                    for r, c in coords:
                        self.matrix[r][c] = 1
                    self.ships.append(coords)
                    placed = True

    def can_place(self, coords):
        for r, c in coords:
            for i in range(max(0, r - 1), min(GRID_SIZE, r + 2)):
                for j in range(max(0, c - 1), min(GRID_SIZE, c + 2)):
                    if self.matrix[i][j] != 0:
                        return False
        return True

    def receive_shot(self, row, col):
        if self.matrix[row][col] in [2, 3]:
            return None

        if self.matrix[row][col] == 0:
            self.matrix[row][col] = 2
            return 'miss'

        if self.matrix[row][col] == 1:
            self.matrix[row][col] = 3
            for ship in self.ships:
                if (row, col) in ship:
                    if all(self.matrix[r][c] == 3 for r, c in ship):
                        return 'sunk'
                    return 'hit'

    def to_dict(self):
        return {
            "matrix": self.matrix,
            "ships": [list(map(list, ship)) for ship in self.ships]
        }

    @classmethod
    def from_dict(cls, data):
        board = cls.__new__(cls)
        board.matrix = data["matrix"]
        board.ships = [list(map(tuple, ship)) for ship in data["ships"]]
        return board


class BattleshipGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Морской Бой")
        self.root.resizable(False, False)

        self.player_board = Board()
        self.enemy_board = Board()

        self.ai_hunting_targets = []
        self.ai_last_hits = []
        self.player_turn = True

        self._anim_flash_count = 0
        self._anim_row = 0
        self._anim_col = 0
        self._anim_offset_x = 0
        self._anim_callback = None

        self.setup_ui()

        if os.path.exists(SAVE_FILE):
            if messagebox.askyesno("Загрузка", "Найдено сохранение. Продолжить прошлую игру?"):
                self.load_game()

    def setup_ui(self):
        self.canvas = tk.Canvas(self.root, width=750, height=430, bg="#f0f0f0")
        self.canvas.pack()

        self.canvas.create_text(200, 30, text="Ваше поле", font=("Arial", 14, "bold"), fill="#333")
        self.canvas.create_text(550, 30, text="Поле Компьютера", font=("Arial", 14, "bold"), fill="#333")

        btn_frame = tk.Frame(self.root, bg="#f0f0f0")
        btn_frame.pack(pady=4)

        tk.Button(btn_frame, text="💾 Сохранить", command=self.save_game,
                  font=("Arial", 10), bg="#4A90E2", fg="white", padx=10).pack(side=tk.LEFT, padx=6)
        tk.Button(btn_frame, text="🗑 Удалить сохранение", command=self.delete_save,
                  font=("Arial", 10), bg="#aaa", fg="white", padx=10).pack(side=tk.LEFT, padx=6)
        self.draw_grids()
        self.render_boards()

        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def draw_grids(self):
        for i in range(GRID_SIZE + 1):
            self.canvas.create_line(OFFSET_X_PLAYER + i * CELL_SIZE, OFFSET_Y,
                                    OFFSET_X_PLAYER + i * CELL_SIZE, OFFSET_Y + GRID_SIZE * CELL_SIZE, fill="#ccc")
            self.canvas.create_line(OFFSET_X_PLAYER, OFFSET_Y + i * CELL_SIZE,
                                    OFFSET_X_PLAYER + GRID_SIZE * CELL_SIZE, OFFSET_Y + i * CELL_SIZE, fill="#ccc")
            self.canvas.create_line(OFFSET_X_ENEMY + i * CELL_SIZE, OFFSET_Y,
                                    OFFSET_X_ENEMY + i * CELL_SIZE, OFFSET_Y + GRID_SIZE * CELL_SIZE, fill="#ccc")
            self.canvas.create_line(OFFSET_X_ENEMY, OFFSET_Y + i * CELL_SIZE,
                                    OFFSET_X_ENEMY + GRID_SIZE * CELL_SIZE, OFFSET_Y + i * CELL_SIZE, fill="#ccc")

    def render_boards(self):
        self.canvas.delete("dynamic")
        self.draw_cells(self.player_board, OFFSET_X_PLAYER, show_ships=True)
        self.draw_cells(self.enemy_board, OFFSET_X_ENEMY, show_ships=False)

    def draw_cells(self, board, offset_x, show_ships):
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                state = board.matrix[r][c]
                x1 = offset_x + c * CELL_SIZE
                y1 = OFFSET_Y + r * CELL_SIZE
                x2 = x1 + CELL_SIZE
                y2 = y1 + CELL_SIZE

                if state == 1 and show_ships:
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill="#4A90E2", tags="dynamic")
                elif state == 2:
                    self.canvas.create_oval(x1 + 10, y1 + 10, x2 - 10, y2 - 10, fill="#777", tags="dynamic")
                elif state == 3:
                    self.canvas.create_line(x1+5, y1+5, x2-5, y2-5, fill="#D0021B", width=3, tags="dynamic")
                    self.canvas.create_line(x1+5, y2-5, x2-5, y1+5, fill="#D0021B", width=3, tags="dynamic")

    def animate_hit(self, row, col, offset_x, callback):
        self._anim_flash_count = 0
        self._anim_row = row
        self._anim_col = col
        self._anim_offset_x = offset_x
        self._anim_callback = callback
        self._do_flash()

    def _do_flash(self):
        x1 = self._anim_offset_x + self._anim_col * CELL_SIZE
        y1 = OFFSET_Y + self._anim_row * CELL_SIZE
        x2 = x1 + CELL_SIZE
        y2 = y1 + CELL_SIZE

        self.canvas.delete("anim_flash")

        if self._anim_flash_count % 2 == 0:
            color = "#FF6600"
        else:
            color = "#D0021B"

        self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="", tags="anim_flash")
        self.canvas.create_line(x1+5, y1+5, x2-5, y2-5, fill="white", width=3, tags="anim_flash")
        self.canvas.create_line(x1+5, y2-5, x2-5, y1+5, fill="white", width=3, tags="anim_flash")

        self._anim_flash_count += 1
        if self._anim_flash_count < 6:
            self.root.after(80, self._do_flash)
        else:
            self.canvas.delete("anim_flash")
            self.render_boards()
            if self._anim_callback:
                self._anim_callback()

    def on_canvas_click(self, event):
        if not self.player_turn:
            return

        if OFFSET_X_ENEMY <= event.x < OFFSET_X_ENEMY + GRID_SIZE * CELL_SIZE and \
           OFFSET_Y <= event.y < OFFSET_Y + GRID_SIZE * CELL_SIZE:

            col = (event.x - OFFSET_X_ENEMY) // CELL_SIZE
            row = (event.y - OFFSET_Y) // CELL_SIZE

            result = self.enemy_board.receive_shot(row, col)
            if result is None:
                return

            if result in ['hit', 'sunk']:
                self.player_turn = False
                def after_anim():
                    self.player_turn = True
                    if self.check_win(self.enemy_board, "Вы победили!"):
                        return
                self.animate_hit(row, col, OFFSET_X_ENEMY, after_anim)
            else:
                self.render_boards()
                if self.check_win(self.enemy_board, "Вы победили!"):
                    return
                self.player_turn = False
                self.root.after(600, self.ai_turn)

    def ai_turn(self):
        if self.player_turn:
            return

        if self.ai_hunting_targets:
            row, col = self.ai_hunting_targets.pop(0)
        else:
            row, col = random.randint(0, GRID_SIZE-1), random.randint(0, GRID_SIZE-1)

        result = self.player_board.receive_shot(row, col)

        if result is None:
            self.root.after(10, self.ai_turn)
            return

        if result in ['hit', 'sunk']:
            self.ai_last_hits.append((row, col))
            if result == 'hit':
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nr, nc = row + dr, col + dc
                    if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE:
                        if self.player_board.matrix[nr][nc] in [0, 1] and (nr, nc) not in self.ai_hunting_targets:
                            self.ai_hunting_targets.insert(0, (nr, nc))
            elif result == 'sunk':
                self.ai_hunting_targets.clear()
                self.ai_last_hits.clear()

            def after_anim():
                if self.check_win(self.player_board, "Компьютер победил!"):
                    return
                self.root.after(600, self.ai_turn)

            self.animate_hit(row, col, OFFSET_X_PLAYER, after_anim)
        else:
            self.render_boards()
            self.player_turn = True

    def check_win(self, board, message):
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                if board.matrix[r][c] == 1:
                    return False
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)
        messagebox.showinfo("Конец игры", message)
        self.root.destroy()
        return True

    def save_game(self):
        data = {
            "player_board": self.player_board.to_dict(),
            "enemy_board": self.enemy_board.to_dict(),
            "ai_hunting_targets": self.ai_hunting_targets,
            "ai_last_hits": self.ai_last_hits,
            "player_turn": self.player_turn
        }
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        messagebox.showinfo("Сохранение", "Игра сохранена!")

    def load_game(self):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.player_board = Board.from_dict(data["player_board"])
            self.enemy_board = Board.from_dict(data["enemy_board"])
            self.ai_hunting_targets = [tuple(t) for t in data["ai_hunting_targets"]]
            self.ai_last_hits = [tuple(h) for h in data["ai_last_hits"]]
            self.player_turn = data["player_turn"]
            self.render_boards()
            if not self.player_turn:
                self.root.after(600, self.ai_turn)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить сохранение:\n{e}")

    def delete_save(self):
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)
            messagebox.showinfo("Удалено", "Сохранение удалено.")
        else:
            messagebox.showinfo("Удалено", "Сохранения нет.")
            
if __name__ == "__main__":
    root = tk.Tk()
    game = BattleshipGame(root)
    root.mainloop()