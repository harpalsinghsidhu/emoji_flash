"""Emoji Flash - memorize the emojis, then tap them before time runs out.
Touch-only Kivy game. Put NotoEmoji-Regular.ttf next to main.py (see FONT)."""
import math, os, random, struct, wave
from kivy.base import ExceptionHandler, ExceptionManager
from kivy.app import App
from kivy.animation import Animation
from kivy.clock import Clock 
from kivy.core.audio import SoundLoader
from kivy.core.window import Window 
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label 
from kivy.utils import get_color_from_hex as hexc 

_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NotoEmoji-Regular.ttf")
FONT = _f if os.path.exists(_f) else "Roboto"
EMOJI = list("😀😎🤖👻🎃🐱🐶🦊🐼🐸🍕🍔🍩🍎🚀⚽🎸💎🔥🌙⭐🌈🍀🎈")
START_TIME, WRONG_PENALTY, ROUND_BONUS = 20.0, 2.0, 3.0
Window.clearcolor = hexc("#0b0f1f")


def make_sounds(folder):
    """Create tiny wav beeps so no asset files are needed."""
    os.makedirs(folder, exist_ok=True)
    specs = {"ok": (880, .09), "bad": (150, .25), "win": (1200, .25), "over": (90, .6)}
    out = {}
    for name, (freq, dur) in specs.items():
        path = os.path.join(folder, name + ".wav")
        if not os.path.exists(path):
            with wave.open(path, "w") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
                for i in range(int(22050 * dur)):
                    f = freq * (1 + (i / 22050 / dur) * (0.8 if name == "win" else -0.3))
                    v = math.sin(2 * math.pi * f * i / 22050) * (1 - i / (22050 * dur))
                    w.writeframes(struct.pack("<h", int(v * 12000)))
        out[name] = SoundLoader.load(path)
    return out
    
    
class Glass(FloatLayout):
    """Frosted translucent rounded panel."""
    def __init__(self, tint=(1, 1, 1), alpha=.12, radius=22, **kw):
        super().__init__(**kw)
        self.tint, self.alpha, self.radius = tint, alpha, radius
        with self.canvas.before:
            self.c1 = Color(*tint, alpha)
            self.bg = RoundedRectangle(radius=[radius])
            self.c2 = Color(1, 1, 1, .35)
            self.edge = Line(rounded_rectangle=(0, 0, 1, 1, radius), width=1.1)
        self.bind(pos=self.redraw, size=self.redraw)
        
    def redraw(self, *a):
        self.bg.pos, self.bg.size = self.pos, self.size 
        self.edge.rounded_rectangle = (*self.pos, *self.size, self.radius)
        
    def flash(self, tint):
        self.c1.rgba = (*tint, .55)
        Animation(a=self.alpha, duration=.4).start(self.c1)
        
        
class Tile(Glass):
    def __init__(self, emoji, cb, **kw):
        super().__init__(**kw)
        self.emoji, self.cb, self.done = emoji, cb, False
        self.add_widget(Label(text=emoji, font_name=FONT, font_size="38sp",
                              pos_hint={"center_x": .5, "center_y": .5}))
                              
    def on_touch_down(self, t):
        if self.collide_point(*t.pos) and not self.done:
            self.cb(self)
            return True
            
            
class Game(FloatLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.snd = make_sounds(App.get_running_app().user_data_dir)
        self.best, self.state, self.timer_ev = 0, "menu", None
        with self.canvas.before:   # soft glowing orbs behind the glass
            for col, x, y, r in (("#5b2bff", .15, .75, 340), ("#00c2ff", .85, .25, 380), ("#ff2bb0", .5, .1, 260)):
                Color(*hexc(col)[:3], .30)
                self.__dict__.setdefault("orbs", []).append((Ellipse(), x, y, r))
        self.bind(size=self.layout_orbs)
        self.title = Label(text="EMOJI FLASH", font_size="30sp", bold=True,
                           pos_hint={"center_x": .5, "top": .97}, size_hint=(1, .06))
        self.info = Label(text="", font_size="18sp", pos_hint={"center_x": .5, "top": .91}, size_hint=(1, .05))
        self.bar = Glass(tint=(0, .8, 1), alpha=.5, radius=10, size_hint=(.9, .025), pos_hint={"center_x": .5, "top": .85})
        self.show = Glass(size_hint=(.92, .17), pos_hint={"center_x": .5, "top": .81})
        self.showlbl = Label(text="", font_name=FONT, font_size="44sp", pos_hint={"center_x": .5, "center_y": .5})
        self.show.add_widget(self.showlbl)
        self.grid = FloatLayout(size_hint=(.92, .52), pos_hint={"center_x": .5, "y": .04})
        self.start_btn = Glass(tint=(.4, .6, 1), alpha=.3, size_hint=(.7, .12), pos_hint={"center_x": .5, "center_y": .45})
        self.start_btn.add_widget(Label(text="TAP TO START", font_size="22sp", bold=True))
        for w in (self.title, self.info, self.bar, self.show, self.grid, self.start_btn):
            self.add_widget(w)
        self.show.opacity = self.bar.opacity = 0
        
    def layout_orbs(self, *a):
        for e, x, y, r in self.orbs:
            e.size, e.pos = (r, r), (self.width * x - r / 2, self.height * y - r / 2)
            
    def play(self, name):
        if self.snd.get(name):
            self.snd[name].stop(); self.snd[name].play()
            
    # ---- game flow --------------------------------------------------
    def on_touch_down(self, t):
        if self.state in ("menu", "over") and self.start_btn.collide_point(*t.pos):
            self.new_game()
            return True
        return super().on_touch_down(t)
        
    def new_game(self):
        self.level, self.time, self.score = 1, START_TIME, 0
        self.start_btn.opacity = 0
        self.show.opacity = self.bar.opacity = 1
        Clock.unschedule(self.tick)
        Clock.schedule_interval(self.tick, 1 / 30)
        self.next_round()
        
    def next_round(self):
        self.state = "memorize"
        n = min(2 + self.level, 7)
        self.target = random.sample(EMOJI, n)
        self.found = set()
        self.grid.clear_widgets()
        self.showlbl.text = "  ".join(self.target)
        self.show.flash((.3, .6, 1))
        self.showtime = max(1.0, 3.2 - self.level * .2)   # memorize window shrinks
        self.info.text = f"Level {self.level}  Score {self.score}  Memorize!"
        Clock.schedule_once(self.start_pick, self.showtime)
        
    def start_pick(self, dt):
        if self.state != "memorize":
            return 
        self.state = "pick"
        self.showlbl.text = "?  " * len(self.target)
        pool = list(self.target) + random.sample([e for e in EMOJI if e not in self.target], 12 - len(self.target))
        random.shuffle(pool)
        for i, e in enumerate(pool):
            tile = Tile(e, self.on_tile, size_hint=(.23, .23),
                        pos_hint={"x": .01 + (i % 4) * .245, "top": .99 - (i // 4) * .33})
            tile.opacity = 0
            self.grid.add_widget(tile)
            Animation(opacity=1, duration=.25, t="out_quad").start(tile)
        self.info.text = f"Level {self.level}  Score {self.score}  Tap them!"
        
    def on_tile(self, tile):
        if self.state != "pick":
            return 
        if tile.emoji in self.target:
            tile.done = True
            tile.flash((.2, 1, .5))
            self.play("ok"); self.score += 10
            self.found.add(tile.emoji)
            self.burst(tile.center, (.2, 1, .5))
            if len(self.found) == len(self.target):
                self.round_won()
        else:
            self.time -= WRONG_PENALTY
            self.tick(0)
            tile.flash((1, .2, .3))
            self.play("bad"); self.shake()
            self.burst(tile.center, (1, .2, .3))
            self.pop("-%ds" % WRONG_PENALTY, tile.center, (1, .3, .3))
            
    def round_won(self):
        self.state = "won"
        self.time += ROUND_BONUS
        self.level += 1
        self.play("win")
        self.pop("+%ds" % ROUND_BONUS, self.show.center, (.3, 1, .6))
        Clock.schedule_once(lambda dt: self.next_round() if self.state == "won" else None, .7)
        
    def tick(self, dt):
        if self.state in ("menu", "over"):
            return 
        if self.state == "pick":
            self.time -= dt
        frac = max(0, min(1, self.time / START_TIME))
        self.bar.size_hint_x = .9 * frac or .001
        self.bar.c1.rgba = (1 - frac, frac * .8, 1, .55)
        if self.time <= 0:
            self.game_over()
            
    def game_over(self):
        self.state = "over"
        self.best = max(self.best, self.score)
        self.play("over")
        Clock.unschedule(self.tick)
        Clock.unschedule(self.start_pick)
        self.grid.clear_widgets()
        self.showlbl.text = "💥"
        self.info.text = f"Game over! Score {self.score}  Best {self.best}"
        self.start_btn.opacity = 1
        
    # ---- visual effects ----------------------------------------------
    def shake(self):
        x, y = self.grid.pos_hint["center_x"], self.grid.pos_hint["y"]
        x, y = self.grid.pos_hint["center_x"], self.grid.pos_hint["y"]
        a = (Animation(pos_hint={"center_x": x + .02, "y": y}, d=.04)
             + Animation(pos_hint={"center_x": x - .02, "y": y}, d=.04)
             + Animation(pos_hint={"center_x": x, "y": y}, d=.04))
        a.start(self.grid)
        
    def pop(self, text, pos, col):
        lbl = Label(text=text, font_size="30sp", bold=True, color=(*col, 1), center=pos, size_hint=(None, None))
        self.add_widget(lbl)
        anim = Animation(y=lbl.y + 120, opacity=0, d=.8)
        anim.bind(on_complete=lambda *a: self.remove_widget(lbl))
        anim.start(lbl)
        
    def burst(self, pos, col):
        for _ in range(10):
            p = Label(text="●", color=(*col, 1), font_size="14sp", center=pos, size_hint=(None, None), size=(14, 14))
            self.add_widget(p)
            ang, dist = random.uniform(0, 6.28), random.uniform(60, 140)
            a = Animation(center_x=pos[0] + math.cos(ang) * dist, center_y=pos[1] + math.sin(ang) * dist,
                          opacity=0, d=.5, t="out_quad")
            a.bind(on_complete=lambda anim, w: self.remove_widget(w))
            a.start(p)
            
            
class Catch(ExceptionHandler):
    def handle_exception(self, exc):
        import traceback
        Window.add_widget(Label(text=traceback.format_exc()[-900:], font_size="11sp",
                                halign="left", valign="top", size=Window.size,
                                text_size=(Window.width - 20, Window.height - 20)))
        return ExceptionManager.PASS


ExceptionManager.add_handler(Catch())


class EmojiFlashApp(App):
    def build(self):
        try:
            return Game()
        except Exception:
            import traceback
            return Label(text=traceback.format_exc(), font_size="12sp",
                         halign="left", valign="top",
                         text_size=(Window.width - 20, None))
                         

if __name__ == "__main__":
    EmojiFlashApp().run()
    
    
        

