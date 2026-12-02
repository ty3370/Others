import streamlit as st
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 페이지 기본 설정
st.set_page_config(page_title="뉴턴 제2법칙 시뮬레이터", layout="wide")

st.title("🚀 뉴턴 제2법칙 ($F = ma$) 동적 시뮬레이션")
st.markdown("외력, 질량, 마찰계수를 조절하여 물체의 가속도 변화와 운동 궤적을 관찰하세요.")

# --- 사이드바: 물리 변수 입력 ---
st.sidebar.header("⚙️ 물리 변수 설정")
force = st.sidebar.slider("외력 (F) [N]", min_value=0.0, max_value=100.0, value=30.0, step=1.0)
mass = st.sidebar.slider("물체의 질량 (m) [kg]", min_value=1.0, max_value=50.0, value=5.0, step=0.5)
mu = st.sidebar.slider("운동 마찰계수 (μ)", min_value=0.0, max_value=1.0, value=0.2, step=0.05)
duration = st.sidebar.slider("시뮬레이션 시간 (t) [초]", min_value=2.0, max_value=10.0, value=5.0, step=0.5)

# --- 물리량 계산 ---
g = 9.8  # 중력가속도 (m/s^2)
normal_force = mass * g
max_friction = mu * normal_force

# 알짜힘 및 가속도 계산 (정지 상태 출발 가정)
if force > max_friction:
    friction = max_friction
    net_force = force - friction
    acceleration = net_force / mass
else:
    friction = force
    net_force = 0.0
    acceleration = 0.0

# 시간 배열 및 운동 방정식 계산 (등가속도 직선 운동)
fps = 20
t = np.linspace(0, duration, int(duration * fps) + 1)
v = acceleration * t
x = 0.5 * acceleration * (t ** 2)
max_x = max(10.0, np.max(x) * 1.15)  # 트랙 길이 자동 조정

# --- 상단 핵심 지표(KPI) 표시 ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("가해진 외력 (F)", f"{force:.1f} N")
col2.metric("마찰력 (f)", f"{friction:.1f} N")
col3.metric("알짜힘 (F_net)", f"{net_force:.1f} N")
col4.metric("가속도 (a = F_net / m)", f"{acceleration:.2f} m/s²")

if acceleration == 0 and force > 0:
    st.warning("⚠️ 가해진 외력이 마찰력을 이기지 못해 물체가 정지해 있습니다.")

# --- 동적 시뮬레이션 애니메이션 생성 (Plotly) ---
fig_anim = go.Figure(
    data=[
        # 바닥 트랙
        go.Scatter(x=[0, max_x], y=[0, 0], mode="lines", line=dict(color="gray", width=4), name="바닥"),
        # 물체 (초기 위치)
        go.Scatter(
            x=[x[0]], y=[0.5],
            mode="markers+text",
            marker=dict(size=35 + mass * 0.5, color="#FF4B4B", symbol="square"),
            text=[f"{mass}kg"],
            textposition="middle center",
            textfont=dict(color="white", size=11),
            name="물체"
        )
    ],
    layout=go.Layout(
        title="실시간 물체 이동 시뮬레이션 (▶ 재생 버튼을 누르세요)",
        xaxis=dict(range=[-max_x * 0.05, max_x], title="위치 (m)", zeroline=False),
        yaxis=dict(range=[-0.5, 2.0], showticklabels=False, zeroline=False),
        height=280,
        showlegend=False,
        updatemenus=[dict(
            type="buttons",
            showactive=False,
            y=1.15,
            x=0.0,
            xanchor="left",
            buttons=[
                dict(
                    label="▶ 재생",
                    method="animate",
                    args=[None, dict(frame=dict(duration=1000/fps, redraw=True), fromcurrent=True)]
                ),
                dict(
                    label="⏸ 일시정지",
                    method="animate",
                    args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")]
                )
            ]
        )]
    ),
    frames=[
        go.Frame(
            data=[
                go.Scatter(x=[0, max_x], y=[0, 0]),
                go.Scatter(
                    x=[x[k]], y=[0.5],
                    text=[f"{mass}kg<br>({x[k]:.1f}m)"],
                    textposition="top center"
                )
            ],
            name=f"frame_{k}"
        ) for k in range(len(t))
    ]
)

st.plotly_chart(fig_anim, use_container_width=True)

# --- 시간에 따른 물리량 변화 그래프 ---
st.subheader("📊 시간에 따른 운동 그래프")
fig_graphs = make_subplots(rows=1, cols=3, subplot_titles=("위치 - 시간 (s-t)", "속도 - 시간 (v-t)", "가속도 - 시간 (a-t)"))

fig_graphs.add_trace(go.Scatter(x=t, y=x, mode="lines", name="위치 (m)", line=dict(color="#1f77b4", width=3)), row=1, col=1)
fig_graphs.add_trace(go.Scatter(x=t, y=v, mode="lines", name="속도 (m/s)", line=dict(color="#2ca02c", width=3)), row=1, col=2)
fig_graphs.add_trace(go.Scatter(x=t, y=np.full_like(t, acceleration), mode="lines", name="가속도 (m/s²)", line=dict(color="#d62728", width=3)), row=1, col=3)

fig_graphs.update_xaxes(title_text="시간 (s)")
fig_graphs.update_yaxes(title_text="위치 (m)", row=1, col=1)
fig_graphs.update_yaxes(title_text="속도 (m/s)", row=1, col=2)
fig_graphs.update_yaxes(title_text="가속도 (m/s²)", row=1, col=3)
fig_graphs.update_layout(height=350, showlegend=False)

st.plotly_chart(fig_graphs, use_container_width=True)
