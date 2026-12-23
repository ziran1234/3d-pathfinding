import math
import tkinter as tk
from time import perf_counter
from routing import Grid, route, route_steps

BG, PANEL, INK, MINT, GOLD = '#ffffff', '#f4f7fb', '#19304a', '#008574', '#bd6700'
G = Grid(21, 13)
DEPTH = 7
SQUARE = ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))
CUT = (math.sqrt(2)-1)/2
OCTAGON = ((-CUT,-.5),(CUT,-.5),(.5,-CUT),(.5,CUT),
           (CUT,.5),(-CUT,.5),(-.5,CUT),(-.5,-CUT))


class Lab(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Turtle 3D   /   多层寻路实验室')
        self.tk.call('tk', 'scaling', 1.18 if self.winfo_screenheight() >= 860 else 1.0)
        self.geometry(f'1100x{min(800, self.winfo_screenheight()-90)}')
        self.minsize(850, 650)
        self.configure(bg=BG)
        self.option_add('*Font', '{Microsoft YaHei UI} 10')
        rail = tk.Frame(self, width=244, bg=PANEL)
        rail.pack(side='left', fill='y')
        rail.pack_propagate(False)
        side = tk.Frame(rail, bg=PANEL, padx=16, pady=10)
        side.pack(fill='both', expand=True)
        self.c = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.c.pack(fill='both', expand=True)
        self.mode = tk.IntVar(value=8)
        self.layers = 4
        self.level = tk.IntVar(value=1)
        self.tool = tk.StringVar(value='占用')
        self.price = tk.IntVar(value=4)
        self.radius = tk.IntVar(value=1)
        self.speed = tk.DoubleVar(value=1)
        

        def label(s):
            tk.Label(side, text=s, fg='#48627f', bg=PANEL, anchor='w',
                     justify='left').pack(fill='x', pady=(7, 2))

        def choices(var, pairs, action=None):
            bar = tk.Frame(side, bg=PANEL)
            bar.pack(fill='x', pady=1)
            for name, val in pairs:
                tk.Radiobutton(bar, text=name, variable=var, value=val,
                               command=action, cursor='hand2', indicatoron=False, bg='#e6edf6',
                               fg=INK, selectcolor='#99e5d8', activebackground='#247f87',
                               activeforeground='white', bd=0, pady=4, relief='flat').pack(
                    side='left', expand=True, fill='x', padx=1)

        def button(name, action, primary=False):
            base = MINT if primary else '#e4edf7'
            fg = BG if primary else INK
            b = tk.Button(side, text=name, command=action, bg=base, fg=fg,
                          relief='flat', activebackground='#9de9dc', activeforeground=BG,
                          bd=0, pady=5, cursor='hand2')
            b.pack(fill='x', pady=2)
            b.bind('<Enter>', lambda e: b.configure(bg='#14a695' if primary else '#cfe3f5'))
            b.bind('<Leave>', lambda e: b.configure(bg=base))
            return b

        logo = tk.Canvas(side, height=55, width=200, bg=PANEL, highlightthickness=0)
        logo.pack(fill='x')
        for y, shade in [(33,'#22627a'),(26,'#27ab9f'),(19,MINT)]:
            logo.create_polygon(2,y,21,y-10,40,y,21,y+10,fill=shade,outline=PANEL)
        logo.create_text(52,18,anchor='w',text='TURTLE 3D',fill=INK,font=('Consolas',18,'bold'))
        logo.create_text(52,39,anchor='w',text='A*  多层寻路实验室',fill=MINT)
        self.play_btn = button('▶    开始寻路     R', self.run, True)
        self.pause_btn = button('暂停     Space', self.pause)
        label('移动方向')
        choices(self.mode, [('八向  Octile', 8), ('四向', 4)], self.reset)
        label('过孔代价')
        choices(self.price, [(str(i), i) for i in (1, 4, 8, 16)], self.reset)
        label('过孔净空半径（格）')
        choices(self.radius, [(str(i), i) for i in range(3)], self.reset)
        label('动画速度')
        tk.Scale(side, from_=0.25, to=5, resolution=.25, variable=self.speed,
                 orient='horizontal', bg=PANEL, fg=MINT, troughcolor=BG,
                 highlightthickness=0, bd=0).pack(fill='x')
        row = tk.Frame(side,bg=PANEL)
        row.pack(fill='x',pady=(6,2))
        self.layer_title = tk.Label(row,bg=PANEL,fg=INK)
        self.layer_title.pack(side='left')
        for name,delta in [('+',1),('−',-1)]:
            tk.Button(row,text=name,width=3,bg='#e4edf7',fg=INK,bd=0,cursor='hand2',
                      command=lambda d=delta:self.resize_layers(d)).pack(side='right',padx=1)
        self.layer_bar = tk.Frame(side,bg=PANEL)
        self.layer_bar.pack(fill='x')
        self.layer_choices = []
        for l in range(1,6):
            b = tk.Radiobutton(self.layer_bar,text=f'L{l}',variable=self.level,value=l,
                command=self.draw,indicatoron=False,bg='#e6edf6',fg=INK,bd=0,pady=4,
                selectcolor='#99e5d8',cursor='hand2')
            b.pack(side='left',expand=True,fill='x',padx=1)
            self.layer_choices.append(b)
        self.update_layers()
        for row in [('占用', '全层墙', '擦除'), ('起点', '终点')]:
            choices(self.tool, [(i, i) for i in row])
        tools = tk.Frame(side, bg=PANEL)
        tools.pack(fill='x', pady=(10,2))
        for name, cmd in [('恢复示例',self.demo), ('清空障碍',lambda: self.demo(False))]:
            tk.Button(tools,text=name,command=cmd,bd=0,pady=4,bg='#e4edf7',
                      fg=INK,cursor='hand2').pack(side='left',expand=True,fill='x',padx=1)
        button('视角复位       F', self.home)
        label('右键旋转   ·   滚轮缩放\n中键或 Shift + 左键平移')
        side.update_idletasks()
        self.minsize(850, max(650, side.winfo_reqheight()))
        self.home()
        self.demo()
        self.bind('<space>', lambda e: self.pause())
        self.bind('r', lambda e: self.run())
        self.bind('f', lambda e: self.home())
        c = self.c
        c.bind('<Configure>', lambda e: self.draw())
        c.bind('<MouseWheel>', self.zoom)
        for key in ('<Button-1>', '<B1-Motion>'):
            c.bind(key, self.edit)
        for key in ('Button-3', 'Button-2', 'Shift-Button-1'):
            c.bind('<'+key+'>', self.grab_point)
        c.bind('<B3-Motion>', lambda e: self.drag(e, True))
        c.bind('<B2-Motion>', self.drag)
        c.bind('<Shift-B1-Motion>', self.drag)
        self.after(16, self.tick)

    def update_layers(self):
        self.layer_title.configure(text=f'{self.layers} 层  /  选择编辑层')
        for i, btn in enumerate(self.layer_choices):
            btn.configure(state='normal' if i < self.layers else 'disabled')

    def resize_layers(self, delta):
        count = min(5, max(2, self.layers+delta))
        if count == self.layers:
            return
        self.layers = count
        self.level.set(min(count, self.level.get()))
        self.update_layers()
        if self.sample:
            self.demo()
        else:
            self.reset()

    def demo(self, walls=True):
        self.sample = walls
        self.start, self.end = (2, 6), (18, 6)
        self.blocked, *self.occ = [bytearray(G.nx*G.ny) for _ in range(6)]
        if walls:
            for y in range(G.ny):
                for plane in self.occ[:self.layers-1]:
                    plane[G.index(10, y)] = 1
                if 3 <= y <= 9:
                    self.occ[self.layers-1][G.index(14, y)] = 1
                if 4 <= y <= 8:
                    self.blocked[G.index(6, y)] = 1
        self.reset()

    def reset(self):
        self.play_btn.configure(text='▶    开始寻路     R')
        self.pause_btn.configure(text='暂停     Space', state='disabled', disabledforeground='#8298b4')
        self.phase, self.paused = '就绪', False
        self.visited, self.path = {}, []
        self.cost = self.progress = self.credit = 0
        self.draw()

    def run(self):
        self.reset()
        self.events = route_steps(self.start, {G.index(*self.end)}, self.blocked,
            self.occ, G, layers=self.layers, directions=self.mode.get(), via_cost=self.price.get(),
            via_radius_cells=self.radius.get(), bidirectional=True)
        self.play_btn.configure(text='↻    重新运行     R')
        self.pause_btn.configure(state='normal')
        self.phase = '搜索'
        self.hud()
        self.last = perf_counter()

    def pause(self):
        if self.phase in ('搜索', '回溯', '行进'):
            self.paused = not self.paused
            self.pause_btn.configure(text='▶    继续     Space' if self.paused else '暂停     Space')
            self.hud()

    def home(self):
        self.angle, self.tilt, self.scale = .11, .49, 1
        self.pan = [0, 0]
        if hasattr(self, 'visited'):
            self.draw()

    def grab_point(self, e):
        self.anchor = e.x, e.y

    def drag(self, e, rotate=False):
        if not hasattr(self, 'anchor'):
            return
        dx, dy = e.x-self.anchor[0], e.y-self.anchor[1]
        self.grab_point(e)
        if rotate:
            self.angle += dx*.009
            self.tilt = min(1.43, max(.18, self.tilt+dy*.007))
        else:
            self.pan[0] += dx
            self.pan[1] += dy
        self.draw()

    def zoom(self, e):
        self.scale = min(4, max(.35, self.scale*1.12**(e.delta/120)))
        self.draw()

    def project(self, x, y, l):
        x, y = x-10, y-6
        return (self.cx+self.u*(x*self.a-y*self.b),
                self.cy+self.u*((x*self.b+y*self.a)*self.s-(l-(self.layers+1)/2)*self.gap))

    def edit(self, e):
        l = self.level.get()
        ox, oy = self.project(0, 0, l)
        p, q = (e.x-ox)/self.u, (e.y-oy)/self.u/self.s
        x, y = round(p*self.a+q*self.b), round(q*self.a-p*self.b)
        if not G.inside(x, y):
            return
        self.sample = False
        i, tool = G.index(x, y), self.tool.get()
        if tool in ('起点', '终点'):
            if tool == '起点':
                self.start = x, y
            else:
                self.end = x, y
            self.blocked[i] = 0
            for plane in self.occ:
                plane[i] = 0
        elif (x, y) in (self.start, self.end):
            return
        elif tool == '擦除':
            self.blocked[i] = self.occ[l-1][i] = 0
        elif tool == '全层墙':
            self.blocked[i] = 1
        else:
            self.occ[l-1][i] = 1
        self.reset()

    def paint(self, state, color):
        self.c.itemconfigure(self.tiles[state], fill=color)
        self.c.delete('cursor')
        x,y = self.project(*state)
        self.c.create_oval(x-4,y-4,x+4,y+4,fill=MINT,outline='',tags='cursor')

    def draw(self):
        c = self.c
        c.delete('all')
        w, h = c.winfo_width(), c.winfo_height()
        self.cx, self.cy = w/2+self.pan[0], h/2+self.pan[1]
        self.a, self.b = math.cos(self.angle), math.sin(self.angle)
        self.s, self.h = math.sin(self.tilt), math.cos(self.tilt)
        # Exploded view keeps both boards accessible even at steep angles.
        span = (G.nx*abs(self.b)+G.ny*abs(self.a))*self.s
        self.gap = max(DEPTH*self.h, span+1.8)
        self.u = max(1, min((w-96)/25, (h-148)/(span+(self.layers-1)*self.gap)))*self.scale
        self.cy += 12
        for x in range(20,w,40):
            c.create_line(x,68,x,h-45,fill='#eaf0f6',dash=(1,39),capstyle='butt')
        self.tiles = {}
        shape = OCTAGON if self.mode.get()==8 else SQUARE
        for l in range(1, self.layers+1):
            edge = MINT if l == self.level.get() else '#5286ac'
            frame = [self.project(x,y,l) for x,y in
                     ((-.5,-.5),(20.5,-.5),(20.5,12.5),(-.5,12.5))]
            c.create_polygon([(x,y+7) for x,y in frame], fill='#b7cadd',
                             outline='#98b0c7', width=2)
            c.create_polygon(frame,fill='#e1edf5',outline='')
            blocks = []
            for y in range(G.ny):
                for x in range(G.nx):
                    state = x, y, l
                    i = G.index(x, y)
                    color = '#ffffff' if l == self.level.get() else '#f7faff'
                    if self.blocked[i]:
                        color = '#d25966'
                    elif self.occ[l-1][i]:
                        color = '#9472d9'
                    elif state in self.visited:
                        color = '#94e2de'
                    corners = [self.project(x+dx, y+dy, l) for dx, dy in
                               shape]
                    if self.blocked[i] or self.occ[l-1][i]:
                        blocks.append((self.project(*state)[1], corners, bool(self.blocked[i])))
                    self.tiles[state] = c.create_polygon(corners, fill=color,
                        outline='#99c8cf' if l == self.level.get() else '#b8ccdf')
            # Draw raised obstacle faces back to front as the camera turns.
            for _, corners, wall in sorted(blocks):
                top, side, rim = (('#ff7784','#953a55','#ffacaa') if wall else
                                  ('#a58af6','#523e92','#c5afff'))
                height = self.u*self.h*(.46 if wall else .31)
                roof = [(x,y-height) for x,y in corners]
                for n in range(len(corners)):
                    if corners[n][0] < corners[n-1][0]:
                        c.create_polygon(corners[n-1],corners[n],roof[n],roof[n-1],
                                         fill=side,outline=BG)
                c.create_polygon(roof,fill=top,outline=rim)
            for pos, name, color in [(self.end, 'G', GOLD), (self.start, 'S', MINT)]:
                if name == 'S' and l != 1:
                    continue
                px, py = self.project(*pos, l)
                r = max(8,self.u*.43)
                c.create_oval(px-r-3,py-r-3,px+r+3,py+r+3,outline=color,width=1,fill=BG)
                c.create_oval(px-r, py-r, px+r, py+r, fill=color, outline='',tags='pins')
                c.create_text(px, py, text=name, fill=BG, tags='pins', font=('Consolas', 9, 'bold'))
            c.create_polygon(frame, fill='', outline=edge, width=2)
            left = min(x for x,y in frame)
            mid = self.project(10,6,l)[1]
            c.create_text(left-12, mid, text=f'L{l}', anchor='e', fill=edge,
                          font=('Consolas', 13, 'bold'))
        c.create_rectangle(0,h-46,w,h,fill='#f7faff',outline='')
        c.create_line(0,h-46,w,h-46,fill='#d8e4ef')
        legend = [('单层占用','#a58af6'), ('全层墙','#ff7784'), ('已搜索','#55beba'),
                  ('回溯',GOLD), ('轨迹',MINT), ('过孔','#2879cc')]
        for n,(name,color) in enumerate(legend):
            x = 20+n*(w-24)/len(legend)
            c.create_rectangle(x,h-28,x+10,h-18,fill=color,outline='')
            c.create_text(x+16,h-23,text=name,anchor='w',fill=INK)
        self.trail()
        self.hud()

    def hud(self):
        c = self.c
        c.delete('hud')
        title = '已暂停' if self.paused else self.phase
        cost = f'{self.cost:.2f}' if self.path else '—'
        stats = [('运行状态', title), ('移动模式', '八向' if self.mode.get()==8 else '四向'),
                 ('已探索', len(self.visited)), ('路径步数', len(self.path)-1 if self.path else '—'),
                 ('总代价', cost)]
        width = c.winfo_width()
        c.create_rectangle(0,0,width,66,fill='#f7faff',outline='',tags='hud')
        if self.phase in ('完成','无可达路径'):
            self.pause_btn.configure(state='disabled')
        accent = GOLD if self.paused else '#ff7784' if self.phase=='无可达路径' else MINT
        c.create_line(0,65,width,65,fill='#d8e4ef',tags='hud')
        c.create_line(0,65,width/5,65,fill=accent,width=2,tags='hud')
        for n,(name,value) in enumerate(stats):
            if n:
                c.create_line(n*width/5,14,n*width/5,51,fill='#d8e4ef',tags='hud')
            x = 18+n*width/len(stats)
            c.create_text(x,16,text=name,anchor='w',fill='#526b86',tags='hud')
            c.create_text(x,42,text=value,anchor='w',fill=accent if n==0 else GOLD if n==4 else INK,
                          font=('Microsoft YaHei UI',13,'bold'),tags='hud')

    def trail(self):
        c = self.c
        c.delete('trail')
        pts = [self.project(*v) for v in self.path]
        if len(pts) > 1:
            c.create_line(pts, fill=BG, width=6, tags='trail')
            for i in range(1,len(pts)):
                if self.path[i-1][2] != self.path[i][2]:
                    c.create_line(pts[i-1:i+1], fill='#4274ae', width=7, tags='trail')
                    for px,py in pts[i-1:i+1]:
                        c.create_oval(px-6,py-6,px+6,py+6,fill=BG,outline='#2879cc',
                                      width=3,tags='trail')
            c.create_line(pts, fill=GOLD, width=3, dash=(5, 4), tags='trail')
        c.tag_raise('pins')
        if self.phase not in ('行进', '完成'):
            return
        k = int(self.progress)
        x, y = pts[k]
        a, b = pts[min(k+1, len(pts)-1)]
        angle = math.atan2(b-y, a-x)
        x, y = x+(a-x)*(self.progress-k), y+(b-y)*(self.progress-k)
        c.create_line(pts[:k+1]+[(x,y)], fill=MINT, width=4, tags='trail')
        c.tag_raise('pins')
        r = max(13, self.u*.67)
        stride = .16*math.sin(self.progress*math.pi)

        def dot(i, j, size, color):
            px = x+r*(i*math.cos(angle)-j*math.sin(angle))
            py = y+r*(i*math.sin(angle)+j*math.cos(angle))
            d = r*size
            c.create_oval(px-d, py-d, px+d, py+d, fill=color, outline=BG, tags='trail')

        for side in (-1, 1):
            for foot in (-.42, .42):
                dot(foot+side*stride, side*.58, .25, MINT)
        dot(.87, 0, .39, MINT)
        dot(1, .15, .07, BG)
        dot(1, -.15, .07, BG)
        dot(0, 0, .73, '#168657')
        dot(0, 0, .60, '#afea78')
        for n in range(6):
            t = n*math.pi/3 + angle
            px,py = x+r*.42*math.cos(t),y+r*.42*math.sin(t)
            d = r*.17
            c.create_oval(px-d,py-d,px+d,py+d,fill='#359765',outline='',tags='trail')
        dot(0, 0, .26, '#238557')
        c.tag_raise('hud')

    def tick(self):
        now = perf_counter()
        dt = min(.1, now-getattr(self, 'last', now))*self.speed.get()
        self.last = now
        if not self.paused and self.phase in ('搜索', '回溯'):
            self.credit += dt*(85 if self.phase == '搜索' else 12)
            while self.credit >= 1:
                self.credit -= 1
                event = next(self.events, None)
                if event is None or event[0] == 'trace':
                    self.c.delete('cursor')
                if event is None:
                    self.path.reverse()
                    self.phase = '行进' if self.path else '无可达路径'
                    self.trail()
                    break
                kind, state, cost = event
                if kind == 'search':
                    self.visited[state] = cost
                    self.paint(state, '#94e2de')
                else:
                    self.phase, self.cost = '回溯', cost
                    self.path.append(state)
                    self.credit = 0
                    self.trail()
            self.hud()
        elif not self.paused and self.phase == '行进':
            k = int(self.progress)
            via = self.path[k][2] != self.path[min(k+1, len(self.path)-1)][2]
            self.progress = min(k+1, len(self.path)-1, self.progress+dt*(1.5 if via else 6))
            if self.progress == len(self.path)-1:
                self.phase = '完成'
                self.hud()
            self.trail()
        self.after(16, self.tick)


if __name__ == '__main__':
    Lab().mainloop()


