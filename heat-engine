import time
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title="열기관 동적 시뮬레이션", layout="wide")

st.title("열기관(Heat Engine) 동적 시뮬레이션")
st.caption("피스톤의 팽창·압축 운동과 P-V 선도의 상태 변화를 실시간으로 확인합니다.")

# --- 사이드바 설정 ---
with st.sidebar:
    st.header("1. 열기관 및 작동 유체 설정")
    engine_type = st.selectbox(
        "열기관 사이클 선택",
        ["카르노 기관 (Carnot)", "오토 기관 (Otto - 가솔린)", "디젤 기관 (Diesel)"]
    )
    gamma = st.slider("단열 지수 (γ = Cp/Cv)", 1.10, 1.67, 1.40, 0.01)
    n_mol = 1.0
    R = 8.314  # J/(mol·K)

    st.header("2. 사이클 조건")
    if "카르노" in engine_type:
        T_high = st.slider("고열원 온도 T_H (K)", 500, 1200, 800, 20)
        T_low = st.slider("저열원 온도 T_C (K)", 250, 450, 300, 10)
        v_ratio_iso = st.slider("등온 팽창비 (V2 / V1)", 1.5, 4.0, 2.5, 0.1)
    elif "오토" in engine_type:
        comp_ratio = st.slider("압축비 (r = V1 / V2)", 6.0, 14.0, 9.0, 0.5)
        heat_ratio = st.slider("가열 온도비 (T3 / T2)", 1.5, 4.0, 2.5, 0.1)
    else:  # 디젤
        comp_ratio = st.slider("압축비 (r = V1 / V2)", 12.0, 22.0, 18.0, 0.5)
        cutoff_ratio = st.slider("분사 마감비 (ρ = V3 / V2)", 1.2, 3.0, 2.0, 0.1)

    st.header("3. 애니메이션 제어")
    is_running = st.toggle("시뮬레이션 자동 재생", value=True)
    speed = st.slider("재생 속도 (초/프레임)", 0.02, 0.20, 0.05, 0.01)


# --- 열역학 사이클 계산 함수 ---
def compute_cycle():
    pts_per_step = 40
    V_list, P_list, T_list, stage_list = [], [], [], []

    if "카르노" in engine_type:
        V1 = 1.0  # L
        P1 = (n_mol * R * T_high) / (V1 * 1e-3) / 1e5  # bar

        # 1->2: 등온 팽창 (고열원 흡수)
        V2 = V1 * v_ratio_iso
        v12 = np.linspace(V1, V2, pts_per_step)
        p12 = (n_mol * R * T_high) / (v12 * 1e-3) / 1e5
        t12 = np.full_like(v12, T_high)

        # 2->3: 단열 팽창
        V3 = V2 * (T_high / T_low) ** (1.0 / (gamma - 1.0))
        v23 = np.linspace(V2, V3, pts_per_step)
        p23 = p12[-1] * (V2 / v23) ** gamma
        t23 = T_high * (V2 / v23) ** (gamma - 1.0)

        # 3->4: 등온 압축 (저열원 방출)
        V4 = V3 / v_ratio_iso
        v34 = np.linspace(V3, V4, pts_per_step)
        p34 = (n_mol * R * T_low) / (v34 * 1e-3) / 1e5
        t34 = np.full_like(v34, T_low)

        # 4->1: 단열 압축
        v41 = np.linspace(V4, V1, pts_per_step)
        p41 = p34[-1] * (V4 / v41) ** gamma
        t41 = T_low * (V4 / v41) ** (gamma - 1.0)

        stages = ["1→2 등온 팽창 (흡열)", "2→3 단열 팽창 (동력)", "3→4 등온 압축 (방열)", "4→1 단열 압축"]
        eff = 1.0 - (T_low / T_high)

    elif "오토" in engine_type:
        T1 = 300.0
        V2 = 0.5  # L
        V1 = V2 * comp_ratio
        P1 = (n_mol * R * T1) / (V1 * 1e-3) / 1e5

        # 1->2: 단열 압축
        v12 = np.linspace(V1, V2, pts_per_step)
        p12 = P1 * (V1 / v12) ** gamma
        t12 = T1 * (V1 / v12) ** (gamma - 1.0)
        T2, P2 = t12[-1], p12[-1]

        # 2->3: 등적 가열 (점화)
        T3 = T2 * heat_ratio
        P3 = P2 * heat_ratio
        v23 = np.full(pts_per_step, V2)
        p23 = np.linspace(P2, P3, pts_per_step)
        t23 = np.linspace(T2, T3, pts_per_step)

        # 3->4: 단열 팽창 (동력)
        v34 = np.linspace(V2, V1, pts_per_step)
        p34 = P3 * (V2 / v34) ** gamma
        t34 = T3 * (V2 / v34) ** (gamma - 1.0)
        P4, T4 = p34[-1], t34[-1]

        # 4->1: 등적 냉각 (배기)
        v41 = np.full(pts_per_step, V1)
        p41 = np.linspace(P4, P1, pts_per_step)
        t41 = np.linspace(T4, T1, pts_per_step)

        stages = ["1→2 단열 압축", "2→3 등적 가열 (점화)", "3→4 단열 팽창 (동력)", "4→1 등적 방열"]
        eff = 1.0 - (1.0 / (comp_ratio ** (gamma - 1.0)))

    else:  # 디젤 기관
        T1 = 300.0
        V2 = 0.4  # L
        V1 = V2 * comp_ratio
        P1 = (n_mol * R * T1) / (V1 * 1e-3) / 1e5

        # 1->2: 단열 압축
        v12 = np.linspace(V1, V2, pts_per_step)
        p12 = P1 * (V1 / v12) ** gamma
        t12 = T1 * (V1 / v12) ** (gamma - 1.0)
        T2, P2 = t12[-1], p12[-1]

        # 2->3: 등압 가열 (연료 분사 및 연소)
        V3 = V2 * cutoff_ratio
        T3 = T2 * cutoff_ratio
        v23 = np.linspace(V2, V3, pts_per_step)
        p23 = np.full(pts_per_step, P2)
        t23 = np.linspace(T2, T3, pts_per_step)

        # 3->4: 단열 팽창
        v34 = np.linspace(V3, V1, pts_per_step)
        p34 = P2 * (V3 / v34) ** gamma
        t34 = T3 * (V3 / v34) ** (gamma - 1.0)
        P4, T4 = p34[-1], t34[-1]

        # 4->1: 등적 방열
        v41 = np.full(pts_per_step, V1)
        p41 = np.linspace(P4, P1, pts_per_step)
        t41 = np.linspace(T4, T1, pts_per_step)

        stages = ["1→2 단열 압축", "2→3 등압 가열 (연소)", "3→4 단열 팽창 (동력)", "4→1 등적 방열"]
        eff = 1.0 - (1.0 / (comp_ratio ** (gamma - 1.0))) * (
            (cutoff_ratio ** gamma - 1.0) / (gamma * (cutoff_ratio - 1.0))
        )

    for v_arr, p_arr, t_arr, stg in zip([v12, v23, v34, v41], [p12, p23, p34, p41], [t12, t23, t34, t41], stages):
        V_list.extend(v_arr)
        P_list.extend(p_arr)
        T_list.extend(t_arr)
        stage_list.extend([stg] * len(v_arr))

    V_arr = np.array(V_list)
    P_arr = np.array(P_list)
    T_arr = np.array(T_list)
    net_work = np.trapezoid(P_arr * 1e5, V_arr * 1e-3)  # J
    return V_arr, P_arr, T_arr, stage_list, eff, net_work


V_arr, P_arr, T_arr, stage_list, efficiency, net_work = compute_cycle()
total_frames = len(V_arr)

if "frame_idx" not in st.session_state:
    st.session_state.frame_idx = 0

if not is_running:
    st.session_state.frame_idx = st.slider("수동 프레임 탐색", 0, total_frames - 1, st.session_state.frame_idx)

idx = st.session_state.frame_idx % total_frames
curr_V, curr_P, curr_T, curr_stage = V_arr[idx], P_arr[idx], T_arr[idx], stage_list[idx]

# --- 상단 핵심 지표 표시 ---
m1, m2, m3, m4 = st.columns(4)
m1.metric("이론 열효율 (η)", f"{efficiency * 100:.1f} %")
m2.metric("사이클당 알짜 일 (W)", f"{net_work:.1f} J")
m3.metric("현재 압력 / 부피", f"{curr_P:.1f} bar / {curr_V:.2f} L")
m4.metric("현재 온도 / 행정", f"{curr_T:.0f} K", curr_stage)

# --- 실린더-피스톤 및 P-V 선도 시각화 ---
fig = make_subplots(
    rows=1, cols=2,
    column_widths=[0.35, 0.65],
    subplot_titles=("실린더-피스톤 상태", "P-V 선도 (압력-부피 그래프)")
)

# 1. 좌측: 실린더 및 기체 색상(온도 비례)
v_min, v_max = V_arr.min(), V_arr.max()
t_min, t_max = T_arr.min(), T_arr.max()
t_norm = np.clip((curr_T - t_min) / (t_max - t_min + 1e-6), 0, 1)

# 저온(파랑) -> 고온(빨강) 색상 보간
r_col = int(40 + 215 * t_norm)
b_col = int(230 - 190 * t_norm)
gas_color = f"rgba({r_col}, 70, {b_col}, 0.75)"

piston_y = curr_V
cyl_top = v_max * 1.15

# 작동 기체 영역
fig.add_shape(
    type="rect", x0=0.2, y0=0.0, x1=0.8, y1=piston_y,
    fillcolor=gas_color, line=dict(width=0), row=1, col=1
)
# 피스톤 헤드 및 커넥팅 로드
fig.add_shape(
    type="rect", x0=0.2, y0=piston_y, x1=0.8, y1=piston_y + v_max * 0.08,
    fillcolor="#4A5568", line=dict(color="black", width=2), row=1, col=1
)
fig.add_shape(
    type="line", x0=0.5, y0=piston_y + v_max * 0.08, x1=0.5, y1=cyl_top + v_max * 0.25,
    line=dict(color="#2D3748", width=6), row=1, col=1
)
# 실린더 외벽
fig.add_shape(
    type="path",
    path=f"M 0.2,{cyl_top} L 0.2,0 L 0.8,0 L 0.8,{cyl_top}",
    line=dict(color="black", width=4), row=1, col=1
)

fig.update_xaxes(range=[0, 1], showticklabels=False, showgrid=False, zeroline=False, row=1, col=1)
fig.update_yaxes(range=[-0.1 * v_max, cyl_top + 0.3 * v_max], title_text="실린더 부피 (L)", row=1, col=1)

# 2. 우측: P-V 선도
fig.add_trace(
    go.Scatter(
        x=V_arr, y=P_arr, mode="lines",
        line=dict(color="rgba(150, 150, 150, 0.5)", width=2, dash="dot"),
        name="전체 사이클"
    ),
    row=1, col=2
)
fig.add_trace(
    go.Scatter(
        x=V_arr[:idx + 1], y=P_arr[:idx + 1], mode="lines",
        line=dict(color="#E53E3E", width=3),
        name="진행 궤적"
    ),
    row=1, col=2
)
fig.add_trace(
    go.Scatter(
        x=[curr_V], y=[curr_P], mode="markers",
        marker=dict(size=14, color="#E53E3E", line=dict(color="white", width=2)),
        name="현재 상태"
    ),
    row=1, col=2
)

fig.update_xaxes(title_text="부피 V (L)", range=[0, v_max * 1.1], row=1, col=2)
fig.update_yaxes(title_text="압력 P (bar)", range=[0, P_arr.max() * 1.1], row=1, col=2)
fig.update_layout(height=520, margin=dict(l=20, r=20, t=50, b=20), showlegend=False)

st.plotly_chart(fig, use_container_width=True)

# --- 자동 프레임 업데이트 ---
if is_running:
    time.sleep(speed)
    st.session_state.frame_idx = (st.session_state.frame_idx + 1) % total_frames
    st.rerun()
