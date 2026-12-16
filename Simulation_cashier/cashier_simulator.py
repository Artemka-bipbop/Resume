import tkinter as tk
from tkinter import ttk
import random

class Simulator:
    def __init__(self, root):
        self.root = root
        root.title("Симулятор касс супермаркета")
        root.geometry("940x680")
        self.arrival_rate = tk.DoubleVar(value=8)
        self.service_time = tk.DoubleVar(value=18)
        self.speed = tk.DoubleVar(value=1)
        self.running = False
        self.build_ui()
        self.reset()
        self.tick()

    def build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")
        ttk.Button(top, text="Старт", command=lambda: self.set_running(True)).pack(side="left", padx=3)
        ttk.Button(top, text="Пауза", command=lambda: self.set_running(False)).pack(side="left", padx=3)
        ttk.Button(top, text="Сброс", command=self.reset).pack(side="left", padx=3)
        ttk.Label(top, text="Покупателей/мин:").pack(side="left", padx=(15, 3))
        self.arrival_value = ttk.Label(top, text=f"{self.arrival_rate.get():.1f}", width=5)
        self.arrival_value.pack(side="left")
        ttk.Scale(
            top, from_=1, to=40, variable=self.arrival_rate, length=120,
            command=lambda value: self.arrival_value.config(text=f"{float(value):.1f}")
        ).pack(side="left", padx=(2, 8))

        ttk.Label(top, text="Обслуживание, сек:").pack(side="left", padx=(8, 3))
        self.service_value = ttk.Label(top, text=f"{self.service_time.get():.1f}", width=5)
        self.service_value.pack(side="left")
        ttk.Scale(
            top, from_=5, to=90, variable=self.service_time, length=120,
            command=lambda value: self.service_value.config(text=f"{float(value):.1f}")
        ).pack(side="left", padx=(2, 0))
        self.canvas = tk.Canvas(self.root, bg="#f3f5f8", height=410)
        self.canvas.pack(fill="both", expand=True, padx=10)
        self.info = ttk.Label(self.root, padding=10, font=("Arial", 11))
        self.info.pack(fill="x")
        self.log = tk.Text(self.root, height=6, state="disabled")
        self.log.pack(fill="x", padx=10, pady=(0, 10))

    def reset(self):
        self.running = False
        self.time = 0
        self.spawn_accum = 0.0
        self.queues = [[] for _ in range(4)]
        self.states = ["open", "open", "closed", "closed"]
        self.timers = [0, 0, 0, 0]
        self.served = 0
        self.total_system_time = 0
        self.next_id = 1
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.draw()

    def set_running(self, value):
        self.running = value

    def event(self, message):
        self.log.config(state="normal")
        self.log.insert("1.0", f"{self.time // 60:02d}:{self.time % 60:02d} — {message}\\n")
        self.log.config(state="disabled")

    def simulate_second(self):
        self.time += 1
        self.spawn_accum += self.arrival_rate.get() / 60
        while self.spawn_accum >= 1:
            self.spawn_accum -= 1
            choices = [i for i, st in enumerate(self.states) if st == "open"]
            i = min(choices, key=lambda k: len(self.queues[k]))
            self.queues[i].append({
                "id": self.next_id,
                "arrival": self.time,
                "remaining": max(1, self.service_time.get() * random.uniform(.7, 1.3))
            })
            self.next_id += 1

        for i, queue in enumerate(self.queues):
            if self.states[i] not in ("open", "closing") or not queue:
                continue
            queue[0]["remaining"] -= 1
            if queue[0]["remaining"] <= 0:
                customer = queue.pop(0)
                self.served += 1
                self.total_system_time += self.time - customer["arrival"]

        total = sum(map(len, self.queues))
        for i, open_at, close_at in [(2, 13, 6), (3, 20, 13)]:
            state = self.states[i]
            if state == "closed":
                self.timers[i] = self.timers[i] + 1 if total >= open_at else 0
                if self.timers[i] >= 30:
                    self.states[i] = "open"
                    self.timers[i] = 0
                    self.event(f"Касса {i + 1} открыта")
            elif state == "open":
                self.timers[i] = self.timers[i] + 1 if total <= close_at else 0
                if self.timers[i] >= 60:
                    self.states[i] = "closing"
                    self.timers[i] = 0
                    self.event(f"Касса {i + 1} завершает очередь")
            else:
                if total >= open_at:
                    self.states[i] = "open"
                    self.event(f"Закрытие кассы {i + 1} отменено")
                elif not self.queues[i]:
                    self.states[i] = "closed"
                    self.event(f"Касса {i + 1} закрыта")

    def draw(self):
        c = self.canvas
        c.delete("all")
        width = max(c.winfo_width(), 700)
        spacing = width / 4
        colors = {"open": "#21a366", "closed": "#df4759", "closing": "#e4a11b"}
        for i in range(4):
            x = spacing * (i + .5)
            st = self.states[i]
            c.create_rectangle(x-65, 35, x+65, 110, fill=colors[st], outline="")
            c.create_text(x, 58, text=f"КАССА {i+1}", fill="white", font=("Arial", 13, "bold"))
            c.create_text(x, 85, text={"open":"РАБОТАЕТ","closed":"ЗАКРЫТА","closing":"ЗАКРЫВАЕТСЯ"}[st], fill="white", font=("Arial", 9))
            for j, customer in enumerate(self.queues[i][:10]):
                y = 140 + j * 23
                c.create_oval(x-10, y-10, x+10, y+10, fill="#3177d6" if j == 0 else "#8cb8ee", outline="")
                c.create_text(x, y, text=str(customer["id"] % 100), fill="white", font=("Arial", 7))
            if len(self.queues[i]) > 10:
                c.create_text(x, 385, text=f"+{len(self.queues[i])-10} покупателей")
            c.create_text(x, 120, text=f"Очередь: {len(self.queues[i])}")
            if i >= 2 and self.timers[i]:
                c.create_text(x, 405, text=f"Таймер: {self.timers[i]} с", fill="#8a5b00")
        total = sum(len(q) for q in self.queues)
        avg = self.total_system_time / self.served if self.served else 0
        self.info.config(text=f"Время: {self.time//60:02d}:{self.time%60:02d}  |  "
                         f"В очередях: {total}  |  Обслужено: {self.served}  |  "
                         f"Среднее время в системе: {avg:.1f} с")

    def tick(self):
        if self.running:
            self.simulate_second()
            self.draw()
        self.root.after(1000, self.tick)

if __name__ == "__main__":
    root = tk.Tk()
    Simulator(root)
    root.mainloop()
