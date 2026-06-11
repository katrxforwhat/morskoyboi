import tkinter as tk
from tkinter import messagebox
import random
import json
import os

CELL = 35
SIZE = 10
PAD = 30
W_WIDTH = CELL * SIZE + PAD * 2
W_HEIGHT = CELL * SIZE + PAD * 2

SHIPS_SET = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]

class SeaBattleGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Морской Бой Классический")
        
        self.phase = "PLACEMENT"
        self.ship_index = 0
        self.horizontal = True
        
        self.player_field = [[0] * 10 for _ in range(10)]
        self.enemy_field = [[0] * 10 for _ in range(10)]
        
        self.ai_mode = "HUNT"
        self.ai_targets = []
        self.ai_first_hit = None
        self.ai_last_hit = None
        
        self.build_ui()
        self.draw_all()

    def build_ui(self):
        top_panel = tk.Frame(self.root, bg="#2c3e50", pady=5)
        top_panel.pack(fill=tk.X)
        
        self.lbl_info = tk.Label(top_panel, text="Разместите 4-палубник. 'R' - повернуть", 
                                 fg="white", bg="#2c3e50", font=("Arial", 11, "bold"))
        self.lbl_info.pack(side=tk.LEFT, padx=10)
        
        tk.Button(top_panel, text="Авторасстановка", command=self.action_auto, bg="#e67e22", fg="white").pack(side=tk.RIGHT, padx=5)
        tk.Button(top_panel, text="Сохранить", command=self.save_game, bg="#27ae60", fg="white").pack(side=tk.RIGHT, padx=5)
        tk.Button(top_panel, text="Загрузить", command=self.load_game, bg="#2980b9", fg="white").pack(side=tk.RIGHT, padx=5)
        
        boards_frame = tk.Frame(self.root, bg="#34495e", padx=10, pady=10)
        boards_frame.pack()
        
        tk.Label(boards_frame, text="ВАШ ФЛОТ", bg="#34495e", fg="white", font=("Arial", 10, "bold")).grid(row=0, column=0)
        self.p_canvas = tk.Canvas(boards_frame, width=W_WIDTH, height=W_HEIGHT, bg="#f7fafc")
        self.p_canvas.grid(row=1, column=0, padx=5)
        self.p_canvas.bind("<Button-1>", self.click_player_field)
        
        tk.Label(boards_frame, text="ФЛОТ ВРАГА", bg="#34495e", fg="white", font=("Arial", 10, "bold")).grid(row=0, column=1)
        self.e_canvas = tk.Canvas(boards_frame, width=W_WIDTH, height=W_HEIGHT, bg="#f7fafc")
        self.e_canvas.grid(row=1, column=1, padx=5)
        self.e_canvas.bind("<Button-1>", self.click_enemy_field)
        
        self.root.bind("<Key>", self.press_key)

    def draw_board(self, canvas, field, show_ships=True):
        canvas.delete("all")
        letters = "АБВГДЕЖЗИК"
        
        for i in range(SIZE):
            x = PAD + i * CELL + CELL // 2
            y = PAD + i * CELL + CELL // 2
            canvas.create_text(x, PAD // 2, text=letters[i], font=("Arial", 9, "bold"), fill="#718096")
            canvas.create_text(PAD // 2, y, text=str(i+1), font=("Arial", 9, "bold"), fill="#718096")
            
        for i in range(SIZE + 1):
            pos = PAD + i * CELL
            canvas.create_line(PAD, pos, W_WIDTH - PAD, pos, fill="#e2e8f0")
            canvas.create_line(pos, PAD, pos, W_HEIGHT - PAD, fill="#e2e8f0")
            
        for r in range(SIZE):
            for c in range(SIZE):
                x1, y1 = PAD + c * CELL + 2, PAD + r * CELL + 2
                x2, y2 = x1 + CELL - 4, y1 + CELL - 4
                val = field[r][c]
                
                if val == 1 and show_ships:
                    canvas.create_rectangle(x1, y1, x2, y2, fill="#4a5568", outline="#2d3748")
                elif val == 2:
                    cx, cy = PAD + c * CELL + CELL // 2, PAD + r * CELL + CELL // 2
                    canvas.create_oval(cx-3, cy-3, cx+3, cy+3, fill="#cbd5e0", outline="")
                elif val == 3:
                    is_sunk = self.check_ship_sunk_at(field, r, c)
                    bg_color = "#e53e3e" if is_sunk else "#ed8936"
                    canvas.create_rectangle(x1, y1, x2, y2, fill=bg_color, outline="#e2e8f0")
                    cx, cy = PAD + c * CELL + CELL // 2, PAD + r * CELL + CELL // 2
                    canvas.create_line(cx-8, cy-8, cx+8, cy+8, fill="white", width=2)
                    canvas.create_line(cx+8, cy-8, cx-8, cy+8, fill="white", width=2)

    def draw_all(self):
        self.draw_board(self.p_canvas, self.player_field, show_ships=True)
        self.draw_board(self.e_canvas, self.enemy_field, show_ships=False)

    def check_placement_valid(self, field, size, r, c, horiz):
        for i in range(size):
            curr_r = r + (0 if horiz else i)
            curr_c = c + (i if horiz else 0)
            
            if not (0 <= curr_r < 10 and 0 <= curr_c < 10):
                return False
                
            for dr in [-1, 0, 1]:
                for dc in [-1, 0, 1]:
                    nr, nc = curr_r + dr, curr_c + dc
                    if 0 <= nr < 10 and 0 <= nc < 10:
                        if field[nr][nc] == 1:
                            return False
        return True

    def place_ship_auto(self, field):
        for size in SHIPS_SET:
            placed = False
            while not placed:
                horiz = random.choice([True, False])
                r = random.randint(0, 9)
                c = random.randint(0, 9)
                if self.check_placement_valid(field, size, r, c, horiz):
                    for i in range(size):
                        field[r + (0 if horiz else i)][c + (i if horiz else 0)] = 1
                    placed = True

    def press_key(self, event):
        if event.char.lower() in ['r', 'к']:
            self.horizontal = not self.horizontal
            self.update_info_label()

    def update_info_label(self):
        if self.phase == "PLACEMENT" and self.ship_index < len(SHIPS_SET):
            rot = "Горизонтально" if self.horizontal else "Вертикально"
            self.lbl_info.config(text=f"Ставим {SHIPS_SET[self.ship_index]}-палубник ({rot}). 'R' - поворот")

    def click_player_field(self, event):
        if self.phase != "PLACEMENT": return
        c = (event.x - PAD) // CELL
        r = (event.y - PAD) // CELL
        
        if 0 <= r < 10 and 0 <= c < 10:
            size = SHIPS_SET[self.ship_index]
            if self.check_placement_valid(self.player_field, size, r, c, self.horizontal):
                for i in range(size):
                    self.player_field[r + (0 if self.horizontal else i)][c + (i if self.horizontal else 0)] = 1
                self.ship_index += 1
                self.draw_all()
                if self.ship_index >= len(SHIPS_SET):
                    self.start_battle()
                else:
                    self.update_info_label()
            else:
                messagebox.showwarning("Внимание", "Нельзя поставить корабль сюда!")

    def action_auto(self):
        if self.phase != "PLACEMENT": return
        self.player_field = [[0] * 10 for _ in range(10)]
        self.place_ship_auto(self.player_field)
        self.start_battle()
    def start_battle(self):
        self.phase = "BATTLE"
        self.place_ship_auto(self.enemy_field)
        self.lbl_info.config(text="Бой! Огонь по правому полю противника!")
        self.draw_all()

    def click_enemy_field(self, event):
        if self.phase != "BATTLE": return
        c = (event.x - PAD) // CELL
        r = (event.y - PAD) // CELL
        
        if 0 <= r < 10 and 0 <= c < 10:
            val = self.enemy_field[r][c]
            if val in [2,3]: return
            
            if val == 1:
                self.enemy_field[r][c] = 3
                self.animate_boom(self.e_canvas, r, c)
                if self.check_ship_sunk_at(self.enemy_field, r, c):
                    self.mark_surrounding_empty(self.enemy_field, r, c)
                self.draw_all()
                self.check_game_over()
            elif val == 0:
                self.enemy_field[r][c] = 2
                self.draw_all()
                self.lbl_info.config(text="Ход компьютера...")
                self.root.after(600, self.enemy_turn)

    def enemy_turn(self):
        if self.phase != "BATTLE": return
        
        if self.ai_mode == "TARGET" and self.ai_targets:
            r, c = self.ai_targets.pop(0)
        else:
            while True:
                r, c = random.randint(0, 9), random.randint(0, 9)
                if self.player_field[r][c] in [0,1]:
                    break
                    
        val = self.player_field[r][c]
        
        if val == 1:
            self.player_field[r][c] = 3
            self.animate_boom(self.p_canvas, r, c)
            
            if self.check_ship_sunk_at(self.player_field, r, c):
                self.mark_surrounding_empty(self.player_field, r, c)
                self.ai_mode = "HUNT"
                self.ai_targets.clear()
                self.ai_first_hit = None
                self.ai_last_hit = None
            else:
                if self.ai_mode == "HUNT":
                    self.ai_mode = "TARGET"
                    self.ai_first_hit = (r, c)
                    self.ai_last_hit = (r, c)
                    for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < 10 and 0 <= nc < 10 and self.player_field[nr][nc] in [0,1]:
                            self.ai_targets.append((nr, nc))
                else:
                    self.ai_last_hit = (r, c)
                    dr = self.ai_last_hit[0] - self.ai_first_hit[0]
                    dc = self.ai_last_hit[1] - self.ai_first_hit[1]
                    if dr != 0: dr //= abs(dr)
                    if dc != 0: dc //= abs(dc)
                    
                    self.ai_targets.clear()
                    for step in [-1, 1, 2, 3]:
                        nr, nc = self.ai_first_hit[0] + dr * step, self.ai_first_hit[1] + dc * step
                        if 0 <= nr < 10 and 0 <= nc < 10 and self.player_field[nr][nc] in[0,1]:
                            self.ai_targets.insert(0, (nr, nc))
                            
            self.draw_all()
            self.check_game_over()
            self.root.after(800, self.enemy_turn)
        else:
            self.player_field[r][c] = 2
            self.draw_all()
            self.lbl_info.config(text="Ваш ход! Огонь!")

    def animate_boom(self, canvas, r, c, radius=3):
        cx = PAD + c * CELL + CELL // 2
        cy = PAD + r * CELL + CELL // 2
        canvas.delete("boom")
        
        if radius < CELL * 0.8:
            canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, 
                               fill="#f6ad55", outline="#e53e3e", width=2, tags="boom")
            self.root.after(30, lambda: self.animate_boom(canvas, r, c, radius + 4))
        else:
            canvas.delete("boom")
            self.draw_all()

    def check_ship_sunk_at(self, field, r, c):
        visited = set()
        to_check = [(r, c)]
        ship_cells = []
        
        while to_check:
            curr_r, curr_c = to_check.pop()
            if (curr_r, curr_c) in visited: continue
            visited.add((curr_r, curr_c))
            ship_cells.append((curr_r, curr_c))
            
            for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
                nr, nc = curr_r + dr, curr_c + dc
                if 0 <= nr < 10 and 0 <= nc < 10 and field[nr][nc] in [0,1]:
                    to_check.append((nr, nc))
                    
        return all(field[br][bc] == 3 for br, bc in ship_cells)

    def mark_surrounding_empty(self, field, r, c):
        visited = set()
        to_check = [(r, c)]
        while to_check:
            cr, cc = to_check.pop()
            if (cr, cc) in visited: continue
            visited.add((cr, cc))
            for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
                nr, nc = cr + dr, cc + dc
                if 0 <= nr < 10 and 0 <= nc < 10 and field[nr][nc] == 3:
                    to_check.append((nr, nc))
                    
        for cr, cc in visited:
            for dr in [-1,0,1]:
                for dc in [-1,0,1]:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < 10 and 0 <= nc < 10 and field[nr][nc] == 0:
                        field[nr][nc] = 2

    def check_game_over(self):
        player_lost = not any(1 in row for row in self.player_field)
        enemy_lost = not any(1 in row for row in self.enemy_field)
        
        if enemy_lost:
            self.phase = "GAME_OVER"
            messagebox.showinfo("Победа!", "Вы полностью уничтожили флот врага!")
        elif player_lost:
            self.phase = "GAME_OVER"
            messagebox.showerror("Поражение", "Компьютер победил. Попробуйте еще раз!")

    MY_FOLDER = r"C:\Saves\MySeaBattle"

    def save_game(self):
        if not os.path.exists(self.MY_FOLDER):
            os.makedirs(self.MY_FOLDER)
            
        full_path = os.path.join(self.MY_FOLDER, "savegame.json")
        
        data = {
            "phase": self.phase,
            "ship_index": self.ship_index,
            "player_field": self.player_field,
            "enemy_field": self.enemy_field,
            "ai_mode": self.ai_mode,
            "ai_targets": self.ai_targets,
            "ai_first_hit": self.ai_first_hit,
            "ai_last_hit": self.ai_last_hit
        }
        with open(full_path, "w") as f:
            json.dump(data, f)
        self.lbl_info.config(text=f"Сохранено в: {full_path}")

    def load_game(self):
        full_path = os.path.join(self.MY_FOLDER, "savegame.json")
        
        if not os.path.exists(full_path):
            messagebox.showerror("Ошибка", f"Файл сохранения не найден по адресу:\n{full_path}")
            return
            
        with open(full_path, "r") as f:
            data = json.load(f)
            
        self.phase = data["phase"]
        self.ship_index = data["ship_index"]
        self.player_field = data["player_field"]
        self.enemy_field = data["enemy_field"]
        self.ai_mode = data["ai_mode"]
        self.ai_targets = [tuple(x) for x in data["ai_targets"]]
        self.ai_first_hit = tuple(data["ai_first_hit"]) if data["ai_first_hit"] else None
        self.ai_last_hit = tuple(data["ai_last_hit"]) if data["ai_last_hit"] else None
        
        self.draw_all()
        if self.phase == "BATTLE":
            self.lbl_info.config(text="Игра успешно загружена! Продолжайте бой.")
        else:
            self.update_info_label()

if __name__ == "__main__":
    window = tk.Tk()
    game = SeaBattleGame(window)
    window.mainloop()
