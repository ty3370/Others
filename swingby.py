import streamlit as st
import numpy as np
import plotly.graph_objects as go

# 페이지 기본 설정
st.set_page_config(
    page_title="스윙바이(Gravity Assist) 궤도 시뮬레이터",
    page_icon="🛰️",
    layout="wide"
)

st.title("🛰️ 스윙바이 (Gravity Assist) 궤도 시뮬레이터")
st.markdown("""
탐사선이 공전하는 행성의 중력장을 스쳐 지나가면서 **행성의 공전 운동량을 얻어 가속(또는 감속)**하는 천체역학 시뮬레이션입니다.
왼쪽 사이드바에서 초기 조건을 조절하여 **가속 스윙바이(행성 뒤쪽 통과)**와 **감속 스윙바이(행성 앞쪽 통과)**를 비교해 보세요.
""")

# ---------------------------------------------------------
# 1. 사이드바 파라미터 설정 (무차원 정규화 단위 사용)
# 태양 질량 M_sun = 1, G = 1, 1 AU = 1 기준 스케일링
# ---------------------------------------------------------
st.sidebar.header("⚙️ 시뮬레이션 설정")

preset = st.sidebar.selectbox(
    "추천 프리셋 선택",
    [
        "직접 설정 (커스텀)",
        "가속 스윙바이 (행성 뒤쪽 통과 - 속도 증가)",
        "감속 스윙바이 (행성 앞쪽 통과 - 속도 감소)",
        "행성 포획 / 충돌 위험 궤도"
    ]
)

# 프리셋 기본값 매핑
if preset == "가속 스윙바이 (행성 뒤쪽 통과 - 속도 증가)":
    def_planet_mass = 0.0030
    def_planet_angle = 42.0
    def_sc_vy = 1.18
    def_sc_vx = 0.08
    def_sc_x = 0.85
elif preset == "감속 스윙바이 (행성 앞쪽 통과 - 속도 감소)":
    def_planet_mass = 0.0030
    def_planet_angle = 62.0
    def_sc_vy = 1.18
    def_sc_vx = 0.08
    def_sc_x = 0.85
elif preset == "행성 포획 / 충돌 위험 궤도":
    def_planet_mass = 0.0040
    def_planet_angle = 49.0
    def_sc_vy = 1.18
    def_sc_vx = 0.08
    def_sc_x = 0.85
else:
    def_planet_mass = 0.0030
    def_planet_angle = 42.0
    def_sc_vy = 1.18
    def_sc_vx = 0.08
    def_sc_x = 0.85

st.sidebar.subheader("🪐 행성 (목성 역할) 설정")
planet_r = 2.0  # 행성 공전 반지름 (고정)
planet_mass = st.sidebar.slider(
    "행성 질량 (태양 질량 대비 비율)",
    min_value=0.0005, max_value=0.0100, value=def_planet_mass, step=0.0005, format="%.4f"
)
planet_start_deg = st.sidebar.slider(
    "행성 초기 위상각 (도)",
    min_value=0.0, max_value=120.0, value=def_planet_angle, step=1.0
)

st.sidebar.subheader("🚀 탐사선 초기 발사 조건")
sc_x0 = st.sidebar.slider("초기 X 위치 (AU)", 0.5, 1.5, def_sc_x, 0.05)
sc_y0 = 0.0
sc_vx0 = st.sidebar.slider("초기 X 방향 속도", -0.5, 0.5, def_sc_vx, 0.02)
sc_vy0 = st.sidebar.slider("초기 Y 방향 속도", 0.5, 1.8, def_sc_vy, 0.02)

sim_duration = st.sidebar.slider("시뮬레이션 총 시간", 2.0, 10.0, 5.5, 0.5)

# ---------------------------------------------------------
# 2. 물리 엔진 (제한 3체 문제 - 4차 룽게-쿠타 RK4 적분)
# ---------------------------------------------------------
G = 1.0
M_sun = 1.0
omega_p = np.sqrt(G * M_sun / (planet_r ** 3))  # 행성 공전 각속도
theta_p0 = np.radians(planet_start_deg)
softening = 0.015  # 근접 시 수치 발산 방지용 연화 인자 (행성 반지름 역할)

def get_planet_state(t):
    theta = theta_p0 + omega_p * t
    px = planet_r * np.cos(theta)
    py = planet_r * np.sin(theta)
    pvx = -planet_r * omega_p * np.sin(theta)
    pvy = planet_r * omega_p * np.cos(theta)
    return px, py, pvx, pvy

def acceleration(x, y, t):
    # 1) 태양에 의한 중력 가속도
    r_sun = np.sqrt(x**2 + y**2)
    ax_sun = -G * M_sun * x / (r_sun**3 + 1e-9)
    ay_sun = -G * M_sun * y / (r_sun**3 + 1e-9)

    # 2) 행성에 의한 중력 가속도
    px, py, _, _ = get_planet_state(t)
    dx = x - px
    dy = y - py
    r_p = np.sqrt(dx**2 + dy**2 + softening**2)
    ax_p = -G * planet_mass * dx / (r_p**3)
    ay_p = -G * planet_mass * dy / (r_p**3)

    return ax_sun + ax_p, ay_sun + ay_p

@st.cache_data
def run_simulation(p_mass, p_deg, x0, y0, vx0, vy0, t_max):
    dt = 0.002
    steps = int(t_max / dt)

    t_arr = np.zeros(steps)
    sc_x = np.zeros(steps)
    sc_y = np.zeros(steps)
    sc_vx = np.zeros(steps)
    sc_vy = np.zeros(steps)
    p_x = np.zeros(steps)
    p_y = np.zeros(steps)
    dist_p = np.zeros(steps)
    speed = np.zeros(steps)

    x, y, vx, vy = x0, y0, vx0, vy0

    for i in range(steps):
        t = i * dt
        px, py, _, _ = get_planet_state(t)

        t_arr[i] = t
        sc_x[i], sc_y[i] = x, y
        sc_vx[i], sc_vy[i] = vx, vy
        p_x[i], p_y[i] = px, py
        dist_p[i] = np.sqrt((x - px)**2 + (y - py)**2)
        speed[i] = np.sqrt(vx**2 + vy**2)

        # RK4 적분 스텝
        ax1, ay1 = acceleration(x, y, t)
        k1_x, k1_y = vx, vy
        k1_vx, k1_vy = ax1, ay1

        ax2, ay2 = acceleration(x + 0.5*dt*k1_x, y + 0.5*dt*k1_y, t + 0.5*dt)
        k2_x, k2_y = vx + 0.5*dt*k1_vx, vy + 0.5*dt*k1_vy
        k2_vx, k2_vy = ax2, ay2

        ax3, ay3 = acceleration(x + 0.5*dt*k2_x, y + 0.5*dt*k2_y, t + 0.5*dt)
        k3_x, k3_y = vx + 0.5*dt*k2_vx, vy + 0.5*dt*k2_vy
        k3_vx, k3_vy = ax3, ay3

        ax4, ay4 = acceleration(x + dt*k3_x, y + dt*k3_y, t + dt)
        k4_x, k4_y = vx + dt*k3_vx, vy + dt*k3_vy
        k4_vx, k4_vy = ax4, ay4

        x += (dt / 6.0) * (k1_x + 2*k2_x + 2*k3_x + k4_x)
        y += (dt / 6.0) * (k1_y + 2*k2_y + 2*k3_y + k4_y)
        vx += (dt / 6.0) * (k1_vx + 2*k2_vx + 2*k3_vx + k4_vx)
        vy += (dt / 6.0) * (k1_vy + 2*k2_vy + 2*k3_vy + k4_vy)

    # 스윙바이 없는 대조군(행성 질량 = 0일 때의 순수 타원 궤도) 계산
    ref_x = np.zeros(steps)
    ref_y = np.zeros(steps)
    rx, ry, rvx, rvy = x0, y0, vx0, vy0
    for i in range(steps):
        ref_x[i], ref_y[i] = rx, ry
        r_s = np.sqrt(rx**2 + ry**2)
        rax = -G * M_sun * rx / (r_s**3 + 1e-9)
        ray = -G * M_sun * ry / (r_s**3 + 1e-9)
        rvx += rax * dt
        rvy += ray * dt
        rx += rvx * dt
        ry += rvy * dt

    return t_arr, sc_x, sc_y, p_x, p_y, dist_p, speed, ref_x, ref_y

t_arr, sc_x, sc_y, p_x, p_y, dist_p, speed, ref_x, ref_y = run_simulation(
    planet_mass, planet_start_deg, sc_x0, sc_y0, sc_vx0, sc_vy0, sim_duration
)

# ---------------------------------------------------------
# 3. 주요 지표(KPI) 계산 및 표시
# ---------------------------------------------------------
min_dist_idx = np.argmin(dist_p)
min_dist = dist_p[min_dist_idx]
t_closest = t_arr[min_dist_idx]

v_initial = speed[0]
v_final = speed[-1]
delta_v = v_final - v_initial
delta_v_pct = (delta_v / v_initial) * 100

col1, col2, col3, col4 = st.columns(4)
col1.metric("초기 탐사선 속력", f"{v_initial:.3f}")
col2.metric("최종 탐사선 속력", f"{v_final:.3f}", f"{delta_v:+.3f} ({delta_v_pct:+.1f}%)")
col3.metric("행성 최근접 거리", f"{min_dist:.3f} AU", f"t = {t_closest:.2f} 시점")
col4.metric(
    "스윙바이 결과 판정",
    "가속 성공 🚀" if delta_v > 0.03 else ("감속 성공 🛑" if delta_v < -0.03 else "효과 미미 ➖")
)

# ---------------------------------------------------------
# 4. 시각화 (궤도 그래프 + 시간에 따른 속력 변화 그래프)
# ---------------------------------------------------------
chart_col1, chart_col2 = st.columns([1.3, 1.0])

with chart_col1:
    st.subheader("🌌 2D 궤도 시뮬레이션 (태양 중심 좌표계)")
    fig_orbit = go.Figure()

    # 행성 공전 궤도 원
    theta_circle = np.linspace(0, 2*np.pi, 200)
    fig_orbit.add_trace(go.Scatter(
        x=planet_r * np.cos(theta_circle),
        y=planet_r * np.sin(theta_circle),
        mode="lines",
        line=dict(color="rgba(255, 165, 0, 0.25)", dash="dot"),
        name="행성 공전 궤도"
    ))

    # 스윙바이 없는 원래 궤도 (점선)
    fig_orbit.add_trace(go.Scatter(
        x=ref_x, y=ref_y,
        mode="lines",
        line=dict(color="gray", dash="dash", width=1.5),
        name="스윙바이 미적용 궤도"
    ))

    # 실제 탐사선 궤도
    fig_orbit.add_trace(go.Scatter(
        x=sc_x, y=sc_y,
        mode="lines",
        line=dict(color="#00CC96", width=3),
        name="탐사선 실제 궤도"
    ))

    # 행성 이동 경로
    fig_orbit.add_trace(go.Scatter(
        x=p_x, y=p_y,
        mode="lines",
        line=dict(color="#FFA15A", width=2),
        name="행성 이동 경로"
    ))

    # 태양 위치
    fig_orbit.add_trace(go.Scatter(
        x=[0], y=[0],
        mode="markers+text",
        marker=dict(size=18, color="#FFD700", line=dict(width=2, color="orange")),
        text=["태양"], textposition="bottom center",
        name="태양"
    ))

    # 최근접 시점의 탐사선 및 행성 위치 표시
    fig_orbit.add_trace(go.Scatter(
        x=[p_x[min_dist_idx]], y=[p_y[min_dist_idx]],
        mode="markers+text",
        marker=dict(size=13, color="#EF553B"),
        text=["최근접 시점 행성"], textposition="top right",
        name="최근접 시점 행성"
    ))
    fig_orbit.add_trace(go.Scatter(
        x=[sc_x[min_dist_idx]], y=[sc_y[min_dist_idx]],
        mode="markers",
        marker=dict(size=9, color="#00CC96", symbol="diamond"),
        name="최근접 시점 탐사선"
    ))

    fig_orbit.update_layout(
        xaxis=dict(title="X (AU)", range=[-3.5, 3.5], scaleanchor="y", scaleratio=1),
        yaxis=dict(title="Y (AU)", range=[-3.5, 3.5]),
        height=520,
        margin=dict(l=20, r=20, t=30, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_orbit, use_container_width=True)

with chart_col2:
    st.subheader("📈 시간에 따른 탐사선 속력 & 거리 변화")
    fig_speed = go.Figure()

    # 탐사선 속력 곡선
    fig_speed.add_trace(go.Scatter(
        x=t_arr, y=speed,
        mode="lines",
        name="태양 기준 탐사선 속력",
        line=dict(color="#636EFA", width=3)
    ))

    # 행성과의 거리 곡선 (보조 Y축)
    fig_speed.add_trace(go.Scatter(
        x=t_arr, y=dist_p,
        mode="lines",
        name="행성과의 거리 (AU)",
        line=dict(color="#EF553B", dash="dot", width=2),
        yaxis="y2"
    ))

    # 최근접 시점 수직선
    fig_speed.add_vline(
        x=t_closest, line_dash="dash", line_color="gray",
        annotation_text="최근접 통과", annotation_position="top left"
    )

    fig_speed.update_layout(
        xaxis=dict(title="경과 시간"),
        yaxis=dict(title="탐사선 속력", side="left"),
        yaxis2=dict(title="행성과의 거리 (AU)", overlaying="y", side="right", showgrid=False),
        height=520,
        margin=dict(l=20, r=20, t=30, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_speed, use_container_width=True)

# ---------------------------------------------------------
# 5. 물리학적 원리 설명
# ---------------------------------------------------------
with st.expander("💡 왜 행성의 뒤쪽을 지나면 빨라지고, 앞쪽을 지나면 느려질까요?"):
    st.markdown("""
    * **행성 기준 좌표계 (관성계 근사):** 행성 입장에서는 탐사선이 접근할 때 빨라졌다가 멀어질 때 다시 느려지므로, 진입 속력과 탈출 속력의 크기가 같고 **진행 방향만 꺾입니다.**
    * **태양 기준 좌표계:** 행성 자체가 태양 주위를 빠른 속도로 공전하고 있습니다.
      * **행성 뒤쪽(공전 방향의 반대편) 통과:** 행성의 중력이 탐사선을 행성의 공전 방향으로 끌어당기면서 운동량을 전달받아 **태양 기준 속력이 크게 증가**합니다 (보이저 1·2호 방식).
      * **행성 앞쪽(공전 방향 쪽) 통과:** 행성의 중력이 탐사선의 진행을 방해하는 방향으로 작용하여 **태양 기준 속력이 감소**합니다 (파커 태양 탐사선, 메신저 탐사선 방식).
    """)
