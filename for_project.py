import numpy as np
import matplotlib.pyplot as plt
import random as rd
from matplotlib.widgets import Slider, Button
data = np.fromfile(r'my_project\2dVelModel_SEG_Salt_210_676.dat', dtype = 'float32')
v_model = data.reshape((210, 676))
ny, nx = v_model.shape
step_x = step_y = 10.0
u_prev = np.zeros_like(v_model)
u_curr = np.zeros_like(v_model)
xs = rd.randint(20, nx-20) * step_x
ys = rd.randint(5, ny-20) * step_y
time_step = (1/(np.max(v_model)*np.sqrt((1/step_x**2) + (1/step_y**2)))) * 0.5
g = 10
n_steps = 300
n_receivers = int(input('Сколько приёмников? '))
priemniks = []
for i in range(n_receivers):
    xp = rd.randint(20, nx - 20) * step_x
    yp = rd.randint(5, ny - 20) * step_y
    priemniks.append([xp, yp])
print('Приёмники:', priemniks)
def check_cfl(v, step_x, step_y, time_step):
    return time_step <= 1/(np.max(v)*np.sqrt((1/step_x**2) + (1/step_y**2))) #критерий CFL
def proizv(u, step_x, step_y, type): #функция расчета производных для первого, второго и смешаного порядков
    res = np.zeros_like(u)
    if type == 'x':
        res[1:-1, 1:-1] = (u[2:, 1:-1] - u[:-2, 1:-1])/(2*step_x)
        return res
    elif type == 'y':
        res[1:-1, 1:-1] = (u[1:-1, 2:] - u[1:-1, :-2])/(2*step_y)
        return res
    elif type == 'xx':
        res[1:-1, 1:-1] = (u[2:, 1:-1] - 2 * u[1:-1, 1:-1] + u[:-2, 1:-1]) / (step_x ** 2)
        return res
    elif type == 'yy':
        res[1:-1, 1:-1] = (u[1:-1, 2:] - 2 * u[1:-1, 1:-1] + u[1:-1, :-2]) / (step_y ** 2)
        return res
    elif type == 'xy' or type == 'yx':
        res[1:-1, 1:-1] = (u[2:, 2:] - u[2:, :-2] - u[:-2, 2:] + u[:-2, :-2])/(4*step_x*step_y)
        return res

def the_next_one(u_prev, u_curr, step_x, step_y, v, time_step, xs, ys, g): #функция для создания новых состояний системы на основе прошлых
    xx = proizv(u_curr, step_x, step_y, "xx")
    yy = proizv(u_curr, step_x, step_y, 'yy')
    u_next = 2*u_curr - u_prev + ((v * time_step)**2) * (xx + yy)
    ix = int(round(xs/step_x))
    iy = int(round(ys/step_y))
    u_next[iy, ix] += g
    return u_next

def some_snapshots(N, Ng, u_prev, u_curr, step_x, step_y, v, time_step, xs, ys, g): #создание списков из с фотками системы
    snaps = [u_curr]
    for i in range(Ng):
        if i >= N:
            return snaps
        u_next = the_next_one(u_prev, u_curr, step_x, step_y, v, time_step, xs, ys, g)
        snaps.append(u_next)
        u_prev = u_curr
        u_curr = u_next
    for i in range(Ng, N):
        u_next = the_next_one(u_prev, u_curr, step_x, step_y, v, time_step, xs, ys, 0)
        snaps.append(u_next)
        u_prev = u_curr
        u_curr = u_next
    return snaps

def seisomotrace(snaps, xp, yp, step_x, step_y): #создание списка занчений для одного приемника сейсмотрассы
    xip = int(round(xp/step_x))
    yip = int(round(yp/step_y))
    strace = []
    for i in snaps:
        strace.append(i[yip, xip])
    return strace

def add_controls(fig, count, on_change, label='Кадр', with_play=False):
    def slider_change(val):
        on_change(int(val))

    ax_slider = fig.add_axes([0.15, 0.08, 0.55, 0.03])
    slider = Slider(ax_slider, label, 0, count - 1, valinit=0, valstep=1)
    slider.on_changed(slider_change)

    ax_prev = fig.add_axes([0.72, 0.05, 0.07, 0.06])
    ax_next = fig.add_axes([0.80, 0.05, 0.07, 0.06])
    btn_prev = Button(ax_prev, '<<')
    btn_next = Button(ax_next, '>>')

    def button_prev(event):
        idx = int(slider.val) - 1
        if idx < 0:
            idx = 0
        slider.set_val(idx)

    def button_next(event):
        idx = int(slider.val) + 1
        if idx >= count:
            idx = count - 1
        slider.set_val(idx)

    btn_prev.on_clicked(button_prev)
    btn_next.on_clicked(button_next)

    controls = [slider, btn_prev, btn_next]

    if with_play:
        ax_play = fig.add_axes([0.88, 0.05, 0.09, 0.06])
        btn_play = Button(ax_play, 'Play')

        playing = [False]
        timer = fig.canvas.new_timer(interval=30)

        def timer_tick():
            if playing[0]:
                idx = int(slider.val) + 1
                if idx >= count:
                    idx = 0
                slider.set_val(idx)

        def button_play(event):
            if playing[0] == False:
                playing[0] = True
                btn_play.label.set_text('Pause')
                timer.start()
            else:
                playing[0] = False
                btn_play.label.set_text('Play')
                timer.stop()
            fig.canvas.draw_idle()

        btn_play.on_clicked(button_play)
        timer.add_callback(timer_tick)

        controls.append(btn_play)
        controls.append(timer)

    fig._controls = controls
    return slider

def animate_snaps(snaps, vmax=50): #делает анимацию
    fig, ax = plt.subplots(figsize=(8, 5))
    plt.subplots_adjust(bottom=0.25)
    im = ax.imshow(snaps[0], cmap='seismic', origin='upper',vmin=0, vmax=vmax, aspect='auto')
    plt.colorbar(im, label='Амплитуда')

    def draw_frame(idx):
        im.set_array(snaps[idx])
        fig.canvas.draw_idle()

    add_controls(fig, len(snaps), draw_frame, label='Кадр', with_play=True)
    plt.show()

def strace_visual(traces, priemniks, time_step):
    if len(traces) == 0:
        print('Нет приёмников')
        return
    times = []
    for i in range(len(traces[0])):
        times.append(i * time_step)

    fig, ax = plt.subplots(figsize=(8, 5), dpi = 300)
    plt.subplots_adjust(bottom=0.25)
    line = ax.plot(times, traces[0], color='green')[0]
    ax.set_title('Приёмник 0: (' + str(priemniks[0][0]) + ', ' + str(priemniks[0][1]) + ')')
    ax.set_xlabel('Время')
    ax.set_ylabel('Амплитуда')
    ax.grid(True)
    max_amp = 0
    for i in traces:
        for c in i:
            if abs(c) > max_amp:
                max_amp = abs(c)
    if max_amp == 0:
        max_amp = 1
    ax.set_ylim(-max_amp * 1.1, max_amp * 1.1)

    def draw_trace(idx):
        line.set_ydata(traces[idx])
        ax.set_title('Приёмник ' + str(idx) + ': (' + str(priemniks[idx][0]) + ', ' + str(priemniks[idx][1]) + ')')
        fig.canvas.draw_idle()

    add_controls(fig, len(traces), draw_trace, label='Приёмник', with_play=False)
    plt.show()

if check_cfl(v_model, step_x, step_y, time_step):
    snaps = some_snapshots(n_steps, 15, u_prev, u_curr, step_x, step_y, v_model, time_step, xs, ys, g)
    choice = int(input('1 — анимация волны, 2 — сейсмотрассы, 3 — оба: '))
    if choice == 1 or choice == 3:
        animate_snaps(snaps, vmax=50)
    if choice == 2 or choice == 3:
        traces = []
        for i in priemniks:
            tr = seisomotrace(snaps, i[0], i[1], step_x, step_y)
            traces.append(tr)
        strace_visual(traces, priemniks, time_step)
else:
    print('CFL нарушен, уменьшите time_step. Максимум:', 1/(np.max(v_model)*np.sqrt((1/step_x**2) + (1/step_y**2))))