"""
KESHAV Sudarshan Chakra Visual
Replaces the arc-reactor rings with a rotating discus (chakra) —
multiple curved blade edges radiating from a glowing central hub,
spinning continuously, speeding up when listening/thinking/speaking.
Gold/saffron/orange colour scheme.
"""
import tkinter as tk
import math

CHAKRA_GOLD   = "#FFB300"
CHAKRA_ORANGE = "#FF6F00"
CHAKRA_CORE   = "#FFD54F"
CHAKRA_DIM    = "#7A4F00"

N_BLADES = 8  # traditional chakra blade count


class ChakraWidget:
    """
    Draws a rotating Sudarshan Chakra on a Tkinter Canvas.
    Call .tick() repeatedly (e.g. via widget.after loop) to animate.
    Call .set_speed(status) to change spin speed based on Keshav's state.
    """
    def __init__(self, canvas: tk.Canvas, cx: int, cy: int, radius: int):
        self.canvas = canvas
        self.cx, self.cy, self.radius = cx, cy, radius
        self.angle = 0.0
        self.speed = 1.5   # degrees per tick, base idle speed
        self._items = []

    def set_speed(self, status: str):
        speeds = {
            "standby":   0.8,
            "online":    1.5,
            "listening": 4.5,
            "thinking":  3.5,
            "speaking":  5.5,
            "offline":   0.3,
        }
        self.speed = speeds.get(status, 1.5)

    def _clear(self):
        for item in self._items:
            self.canvas.delete(item)
        self._items = []

    def draw(self):
        self._clear()
        cx, cy, r = self.cx, self.cy, self.radius

        # Outer thin guide ring
        self._items.append(self.canvas.create_oval(
            cx-r-6, cy-r-6, cx+r+6, cy+r+6,
            outline=CHAKRA_DIM, width=1))

        # Rotating blades — curved triangular spokes radiating outward
        for i in range(N_BLADES):
            blade_angle = self.angle + (360 / N_BLADES) * i
            rad = math.radians(blade_angle)

            # Blade tip (outer point)
            tip_x = cx + r * math.cos(rad)
            tip_y = cy + r * math.sin(rad)

            # Blade base — two points near the hub, offset for curve
            base_spread = 14
            rad_l = math.radians(blade_angle - base_spread)
            rad_r = math.radians(blade_angle + base_spread)
            inner_r = r * 0.32
            base_l_x = cx + inner_r * math.cos(rad_l)
            base_l_y = cy + inner_r * math.sin(rad_l)
            base_r_x = cx + inner_r * math.cos(rad_r)
            base_r_y = cy + inner_r * math.sin(rad_r)

            # Curved edge — approximate with a midpoint bulge
            mid_rad = math.radians(blade_angle - base_spread * 0.4)
            mid_r = r * 0.68
            curve_x = cx + mid_r * math.cos(mid_rad)
            curve_y = cy + mid_r * math.sin(mid_rad)

            color = CHAKRA_GOLD if i % 2 == 0 else CHAKRA_ORANGE

            self._items.append(self.canvas.create_polygon(
                base_l_x, base_l_y, curve_x, curve_y, tip_x, tip_y, base_r_x, base_r_y,
                fill=color, outline=CHAKRA_ORANGE, width=1, smooth=True))

        # Inner ring
        self._items.append(self.canvas.create_oval(
            cx-r*0.32, cy-r*0.32, cx+r*0.32, cy+r*0.32,
            outline=CHAKRA_GOLD, width=2, fill=""))

        # Glowing core
        self._items.append(self.canvas.create_oval(
            cx-r*0.14, cy-r*0.14, cx+r*0.14, cy+r*0.14,
            fill=CHAKRA_CORE, outline=""))
        self._items.append(self.canvas.create_oval(
            cx-r*0.06, cy-r*0.06, cx+r*0.06, cy+r*0.06,
            fill="#FFFFFF", outline=""))

    def tick(self):
        self.angle = (self.angle + self.speed) % 360
        self.draw()


def build_chakra_canvas(parent, bg: str, size: int = 158) -> tuple:
    """
    Convenience builder — creates the canvas + ChakraWidget, returns both.
    Use in place of the old arc-reactor drawing code:

        canvas, chakra = build_chakra_canvas(parent_frame, bg=BG)
        canvas.pack()
        # in your animation loop:
        chakra.set_speed(current_status)
        chakra.tick()
        widget.after(40, animate)
    """
    canvas = tk.Canvas(parent, bg=bg, highlightthickness=0, width=size, height=size)
    chakra = ChakraWidget(canvas, cx=size//2, cy=size//2, radius=int(size*0.42))
    chakra.draw()
    return canvas, chakra
