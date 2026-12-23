"""Turtle 3D • Qt viewer. The routing engine remains independent of Qt."""
import math
import sys
from time import perf_counter

from PySide6.QtCore import Qt, QPointF, QTimer, QRectF
from PySide6.QtGui import (QColor, QPainter, QPen, QPolygonF, QPixmap,
                           QShortcut, QRadialGradient)
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QSlider, QCheckBox, QFrame)
from routing import Grid, route, route_steps

G = Grid(21, 13)
TEAL, INK, GOLD = '#008976', '#19304a', '#d37a11'
D = (math.sqrt(2)-1)/2
OCT = [(-D,-.5),(D,-.5),(.5,-D),(.5,D),(D,.5),(-D,.5),(-.5,D),(-.5,-D)]
BOX = [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
MB = Qt.MouseButton


class Scene(QWidget):
    def __init__(self, lab):
        super().__init__()
        self.lab = lab
        self.setMinimumSize(540, 420)
        self.setMouseTracking(True)
        self.hover = None
        self.cache = {}
        self.cells = {}
        self.home()

    def home(self):
        self.pan = QPointF()
        self.yaw, self.pitch, self.zoom = .12, .54, 1
        self.refresh()

    def refresh(self, *_):
        self.cache.clear()
        self.update()

    def resizeEvent(self, event):
        self.refresh()

    def camera(self):
        m = self.lab
        self.a, self.b = math.cos(self.yaw), math.sin(self.yaw)
        self.s, self.h = math.sin(self.pitch), math.cos(self.pitch)
        span = abs(self.b)*21 + abs(self.a)*13
        self.gap = (span*self.s+2)*self.lab.spacing.value()/100
        self.count = 1 if m.focus.isChecked() else m.n
        self.unit = self.zoom*min((self.width()-95)/25,
            (self.height()-50)/(span*self.s+self.gap*(self.count-1)))
        self.center = QPointF(self.width()/2,self.height()/2)+self.pan

    def point(self, x, y, layer, z=0):
        x, y = x-10, y-6
        level = 0 if self.count == 1 else layer-(self.count+1)/2
        return self.center + QPointF(self.unit*(x*self.a-y*self.b),
            self.unit*((x*self.b+y*self.a)*self.s-level*self.gap-z*self.h))

    def pick(self, pos):
        delta = (pos-self.point(0,0,self.lab.level))/self.unit
        u,v = delta.x(),delta.y()/self.s
        x,y = round(u*self.a+v*self.b),round(v*self.a-u*self.b)
        return (x,y) if G.inside(x,y) else None

    def mousePressEvent(self, e):
        self.anchor = e.position()
        self.last_cell = None
        if e.button() == MB.LeftButton:
            self.mouseMoveEvent(e)

    def mouseMoveEvent(self, e):
        pos = e.position()
        delta = pos-getattr(self,'anchor',pos)
        self.anchor = pos
        self.hover = None
        if e.buttons() & MB.RightButton:
            self.yaw += delta.x()*.008
            self.pitch = min(1.52,max(.19,self.pitch+delta.y()*.008))
            self.refresh()
        elif e.buttons() & MB.MiddleButton or e.modifiers() & Qt.ShiftModifier:
            if e.buttons():
                self.pan += delta
                self.refresh()
        else:
            self.camera()
            self.hover = self.pick(pos)
            if e.buttons() & MB.LeftButton and self.hover and self.hover != self.last_cell:
                self.last_cell = self.hover
                self.lab.edit(*self.hover)
            self.update()

    def leaveEvent(self,e):
        self.hover = None
        self.update()

    def wheelEvent(self,e):
        factor = min(5,max(.35,self.zoom*1.12**(e.angleDelta().y()/120)))/self.zoom
        self.pan += (e.position()-self.center)*(1-factor)
        self.zoom *= factor
        self.refresh()

    def polygon(self,x,y,l,z=0):
        return QPolygonF([self.point(x+i,y+j,l,z) for i,j in self.shape])

    def board(self,l):
        # Rasterize stationary faces once per camera or map change.
        m = self.lab
        image = QPixmap(self.size())
        image.fill(Qt.transparent)
        p = QPainter(image)
        p.setRenderHint(QPainter.Antialiasing)
        frame = QPolygonF([self.point(x,y,l) for x,y in
                           [(-.5,-.5),(20.5,-.5),(20.5,12.5),(-.5,12.5)]])
        p.setPen(Qt.NoPen)
        for offset,fill in [(7,'#dfe8f0'),(4,'#a5bace'),(0,'#dde9f2')]:
            p.setBrush(QColor(fill))
            p.drawPolygon(frame.translated(0,offset))
        blocks = []
        self.cells[l] = {}
        p.setBrush(QColor('#f9fcff'))
        p.setPen(QPen(QColor('#b8cfdf'),.65))
        for y in range(G.ny):
            for x in range(G.nx):
                i = G.index(x,y)
                self.cells[l][x,y] = self.polygon(x,y,l)
                p.drawPolygon(self.cells[l][x,y])
                if m.blocked[i] or m.occ[l-1][i]:
                    blocks.append((self.point(x,y,l).y(),x,y,m.blocked[i]))
        for _,x,y,wall in sorted(blocks):
            bottom = self.polygon(x,y,l)
            top = self.polygon(x,y,l,.55 if wall else .38)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor('#b54958' if wall else '#6350a9'))
            for k in range(len(top)):
                if top[k].x() < top[k-1].x():
                    p.drawPolygon(QPolygonF([bottom[k-1],bottom[k],top[k],top[k-1]]))
            p.setPen(QPen(QColor('#ffffff'),.6))
            p.setBrush(QColor('#fa7881' if wall else '#a28aef'))
            p.drawPolygon(top)
        col = QColor(TEAL if l==m.level else '#6585a7')
        p.setPen(QPen(col,1.5))
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(frame)
        box = QRectF(frame.boundingRect().left()-41,self.point(10,6,l).y()-13,34,26)
        p.setBrush(col)
        p.drawRoundedRect(box,7,7)
        p.setPen(Qt.white)
        p.drawText(box,Qt.AlignCenter,f'L{l}')
        p.end()
        return image

    def paintEvent(self,event):
        m = self.lab
        self.camera()
        self.shape = OCT if m.mode.currentIndex()==0 else BOX
        p = QPainter(self)
        p.fillRect(self.rect(),Qt.white)
        p.setRenderHint(QPainter.Antialiasing)
        visible = [m.level] if self.count==1 else range(1,m.n+1)
        for l in visible:
            p.setOpacity(1 if l==m.level else 1-m.alpha.value()/100)
            if l not in self.cache:
                self.cache[l] = self.board(l)
            p.drawPixmap(0,0,self.cache[l])
            p.setPen(Qt.NoPen)
            for (x,y),cost in m.seen[l-1].items():
                p.setBrush(QColor.fromHsv(172+min(35,int(cost)),110,224))
                p.drawPolygon(self.cells[l][x,y])
            if l==m.level and self.hover:
                p.setBrush(QColor('#65edc7'))
                p.drawPolygon(self.polygon(*self.hover,l))
        p.setOpacity(1)
        points = [self.point(*v) for v in m.path]
        for i in range(1,len(points)):
            a,b = m.path[i-1],m.path[i]
            via = a[2]!=b[2]
            if a[2] not in visible or b[2] not in visible:
                if via and m.level in (a[2],b[2]):
                    p.setBrush(QColor('#327bc4'))
                    p.drawEllipse(points[i],5,5)
                continue
            if via:
                p.setPen(QPen(QColor('#4087cd'),8,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(points[i-1],points[i])
            p.setPen(QPen(QColor(GOLD),2.5,Qt.DashLine))
            p.drawLine(points[i-1],points[i])
            if m.step>i-1:
                p.setPen(QPen(QColor(TEAL),3,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(points[i-1],points[i-1]+(points[i]-points[i-1])*min(1,m.step-i+1))
        for l in visible:
            for xy,label,color in [(m.start,'S',TEAL),(m.goal,'G',GOLD)]:
                if label=='S' and l!=1:
                    continue
                q = self.point(*xy,l)
                p.setBrush(QColor(color))
                p.setPen(QPen(Qt.white,1.6))
                p.drawEllipse(q,10,10)
                p.drawText(QRectF(q.x()-10,q.y()-10,20,20),Qt.AlignCenter,label)
        if m.phase=='搜索' and m.cursor and m.cursor[2] in visible:
            p.setBrush(QColor(TEAL))
            p.drawEllipse(self.point(*m.cursor),5,5)
        if m.phase in ('行进','完成'):
            i = int(m.step)
            if m.path[i][2] in visible:
                a,b = points[i],points[min(i+1,len(points)-1)]
                p.translate(a+(b-a)*(m.step-i))
                p.rotate(math.degrees(math.atan2(b.y()-a.y(),b.x()-a.x())))
                self.turtle(p,m.step)
        p.end()

    def turtle(self,p,t):
        p.setPen(QPen(QColor('#115648'),1))
        p.setBrush(QColor('#65dfb0'))
        for j in (-1,1):
            for i in (-1,1):
                p.drawEllipse(QPointF(i*6+j*math.sin(t*math.pi)*2,j*8),4,3)
        p.drawEllipse(QPointF(11,0),6,5)
        p.setBrush(QColor(INK))
        for j in (-2,2):
            p.drawEllipse(QPointF(13,j),1,1)
        shell = QRadialGradient(-3,-4,15)
        shell.setColorAt(0,QColor('#b3f487'))
        shell.setColorAt(1,QColor('#088263'))
        p.setBrush(shell)
        p.drawEllipse(QPointF(),11,10)
        p.drawPolygon(QPolygonF([QPointF(6*math.cos(i*math.pi/3),6*math.sin(i*math.pi/3))
                                 for i in range(6)]))


class Lab(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Turtle 3D   /   多层寻路实验室    V2')
        self.resize(1180,min(800,self.screen().availableGeometry().height()-54))
        self.setStyleSheet("""
        QWidget {background:white;color:#19304a;font:14px 'Microsoft YaHei UI'}
        #side,#side QLabel,#side QCheckBox,#side QSlider {background:#f3f7fb}
        QLabel#title {font:bold 23px 'Segoe UI';color:#008576}
        QLabel#caption {font:bold 14px 'Microsoft YaHei UI';color:#007b70}
        QPushButton,QComboBox {padding:5px;border:1px solid #d0dfea;
            background:white;border-radius:6px;min-height:18px}
        QPushButton:hover {background:#e0f5f0}
        QPushButton#run {background:#008576;color:white;padding:8px}
        QPushButton#run:hover {background:#006e63}
        QPushButton:disabled {color:#8998aa}
        QSlider::groove:horizontal {background:#d4e2ed;height:5px}
        QSlider::sub-page:horizontal {background:#059c89}
        QSlider::handle:horizontal {background:#007b70;width:14px;margin:-5px 0;border-radius:7px}
        """)
        root = QHBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        side = QFrame()
        side.setObjectName('side')
        side.setFixedWidth(258)
        root.addWidget(side)
        panel = QVBoxLayout(side)
        panel.setContentsMargins(17,15,17,15)
        panel.setSpacing(8)
        body = QVBoxLayout()
        root.addLayout(body,1)
        self.scene = Scene(self)
        self.stats = QLabel()
        self.stats.setMargin(16)
        body.addWidget(self.stats)
        body.addWidget(self.scene,1)
        legend = QLabel('   <font color="#7458ce">● 单层占用</font>&nbsp;&nbsp;&nbsp;&nbsp; <font color="#da4b58">● 全层墙</font>&nbsp;&nbsp;&nbsp;&nbsp; '
                       '<font color="#247db7">● 过孔</font>&nbsp;&nbsp;&nbsp;&nbsp; S 起点&nbsp; G 终点&nbsp;&nbsp;&nbsp;&nbsp; 滚轮缩放 · 右键旋转 · 中键平移')
        legend.setMargin(10)
        body.addWidget(legend)

        def label(text,name='caption'):
            widget = QLabel(text)
            widget.setObjectName(name)
            panel.addWidget(widget)

        def button(text,fn):
            b = QPushButton(text)
            b.clicked.connect(lambda:fn())
            b.setFocusPolicy(Qt.NoFocus)
            panel.addWidget(b)
            return b

        def combo(name,values,index=0):
            row = QHBoxLayout()
            row.addWidget(QLabel(name))
            box = QComboBox()
            box.addItems(list(map(str,values)))
            box.setCurrentIndex(index)
            row.addWidget(box,1)
            panel.addLayout(row)
            return box

        def slider(name,lo,hi,val,suffix):
            row = QHBoxLayout()
            out = QLabel()
            control = QSlider(Qt.Horizontal)
            control.setRange(lo,hi)
            control.setValue(val)
            def display(v):
                out.setText(name+'  '+(f'{v/4:g}' if suffix=='×' else str(v))+suffix)
            display(val)
            control.valueChanged.connect(display)
            row.addWidget(out)
            row.addWidget(control,1)
            panel.addLayout(row)
            return control

        label('TURTLE   /   3D   v2','title')
        self.play = button('▶   开始寻路    R',self.run)
        self.play.setObjectName('run')
        self.hold = button('暂停    Space',self.pause)
        label('01    寻路参数')
        self.mode = combo('移动模式',['八向 · Octile','四向 · 曼哈顿'])
        self.cost_box = combo('过孔代价',[1,4,8,16],1)
        self.radius = combo('净空半径',[0,1,2],1)
        self.speed = slider('速度',1,20,4,'×')
        label('02    图层与视角')
        self.layers = combo('图层总数',range(2,6),2)
        self.active = combo('编辑图层',['L1','L2','L3','L4'])
        self.spacing = slider('层间距',25,160,100,'%')
        self.alpha = slider('其他层透明度',0,100,10,'%')
        self.focus = QCheckBox('仅显示编辑层')
        panel.addWidget(self.focus)
        button('复位视角    F',self.scene.home)
        label('03    左键编辑')
        self.tool = combo('工具',['单层占用','全层墙','擦除','起点','终点'])
        button('恢复示例',self.demo)
        button('清空障碍',lambda:self.demo(False))
        panel.addStretch()
        for box in [self.mode,self.cost_box,self.radius]:
            box.currentIndexChanged.connect(self.reset)
        self.layers.currentIndexChanged.connect(self.resize_layers)
        self.active.currentIndexChanged.connect(self.scene.refresh)
        self.alpha.valueChanged.connect(lambda: self.scene.update())
        self.spacing.valueChanged.connect(self.scene.refresh)
        self.focus.toggled.connect(self.scene.refresh)
        for key,fn in [('R',self.run),('Space',self.pause),('F',self.scene.home)]:
            QShortcut(key,self,activated=fn)
        self.demo()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)

    @property
    def n(self):
        return int(self.layers.currentText())

    @property
    def level(self):
        return self.active.currentIndex()+1

    def resize_layers(self):
        old = self.level
        self.active.clear()
        self.active.addItems([f'L{i+1}' for i in range(self.n)])
        self.active.setCurrentIndex(min(self.n,old)-1)
        if self.sample:
            self.demo()
        else:
            self.reset()

    def demo(self,walls=True):
        self.sample = walls
        self.start,self.goal = (2,6),(18,6)
        self.blocked,*self.occ = [bytearray(G.nx*G.ny) for _ in range(6)]
        if walls:
            for y in range(G.ny):
                for plane in self.occ[:self.n-1]:
                    plane[G.index(10,y)] = 1
                if 3<=y<=9:
                    self.occ[self.n-1][G.index(14,y)] = 1
                if 4<=y<=8:
                    self.blocked[G.index(6,y)] = 1
        self.reset()

    def edit(self,x,y):
        i,tool = G.index(x,y),self.tool.currentIndex()
        if tool<3 and (x,y) in (self.start,self.goal):
            return
        self.sample = False
        if tool>=3:
            if tool==3:
                self.start = x,y
            else:
                self.goal = x,y
            for plane in self.occ:
                plane[i] = 0
            self.blocked[i] = 0
        elif tool==2:
            self.blocked[i] = self.occ[self.level-1][i] = 0
        elif tool==1:
            self.blocked[i] = 1
        else:
            self.occ[self.level-1][i] = 1
        self.reset()

    def reset(self):
        self.phase,self.paused = '就绪',False
        self.path,self.seen = [],[{} for _ in range(self.n)]
        self.cursor = self.events = None
        self.credit = self.step = self.cost = 0
        self.hold.setText('暂停    Space')
        self.hold.setEnabled(False)
        self.play.setText('▶   开始寻路    R')
        self.scene.refresh()
        self.report()

    def report(self):
        phase = '已暂停' if self.paused else self.phase
        cost = f'{self.cost:.2f}' if self.path else '—'
        count = sum(map(len,self.seen))
        self.stats.setText(f'<b style="color:#008576;font-size:18px">{phase}</b>'
            f'&nbsp;&nbsp;&nbsp;&nbsp; 已探索&nbsp;<b>{count}</b>&nbsp;&nbsp;&nbsp;&nbsp; 路径步数&nbsp;<b>{max(0,len(self.path)-1)}</b>'
            f'&nbsp;&nbsp;&nbsp;&nbsp; 总代价&nbsp;<b style="color:#ba6611">{cost}</b>&nbsp;&nbsp;&nbsp;&nbsp; {self.n} 层')
        self.scene.update()

    def run(self):
        self.reset()
        self.events = route_steps(self.start,{G.index(*self.goal)},self.blocked,self.occ,G,
            layers=self.n,via_cost=int(self.cost_box.currentText()),via_radius_cells=self.radius.currentIndex(),
            directions=4 if self.mode.currentIndex() else 8,bidirectional=True)
        self.phase = '搜索'
        self.play.setText('重新运行    R')
        self.hold.setEnabled(True)
        self.last = perf_counter()
        self.report()

    def pause(self):
        if self.hold.isEnabled():
            self.paused = not self.paused
            self.last = perf_counter()
            self.hold.setText('继续    Space' if self.paused else '暂停    Space')
            self.report()

    def tick(self):
        if self.paused or not self.hold.isEnabled():
            return
        now = perf_counter()
        dt = min(.1,now-self.last)*self.speed.value()/4
        self.last = now
        if self.phase=='行进':
            while dt>0 and self.step<len(self.path)-1:
                i = int(self.step)
                rate = 6 if self.path[i][2]==self.path[i+1][2] else 1.5
                advance = min(i+1-self.step,dt*rate)
                self.step += advance
                dt -= advance/rate
            if self.step>=len(self.path)-1:
                self.phase = '完成'
                self.hold.setEnabled(False)
            self.report()
            return
        self.credit += dt*(110 if self.phase=='搜索' else 12)
        while self.credit>=1:
            self.credit -= 1
            event = next(self.events,None)
            if event is None:
                self.path.reverse()
                self.phase = '行进' if self.path else '无可达路径'
                self.hold.setEnabled(bool(self.path))
                break
            kind,state,cost = event
            if kind=='search':
                self.cursor = state
                x,y,l = state
                self.seen[l-1][x,y] = cost
            else:
                self.phase,self.cost,self.credit = '回溯',cost,0
                self.path.append(state)
        self.report()


if __name__=='__main__':
    app = QApplication(sys.argv)
    window = Lab()
    window.show()
    sys.exit(app.exec())

