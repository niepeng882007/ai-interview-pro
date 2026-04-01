"""Global CSS injection for the dual-zone interview UI."""

from __future__ import annotations


def inject_global_css() -> str:
    """Return a <style> block with all custom CSS for the interview UI."""
    return """<style>
/* ===== Interview Zone (Cold) ===== */
.msg-interviewer {
    background: #f0f0f5;
    border-left: 4px solid #1a1a2e;
    border-radius: 0 8px 8px 0;
    padding: 12px 16px;
    margin: 8px 0;
    font-size: 1.05rem;
    font-weight: 500;
    line-height: 1.5;
    color: #1a1a2e;
}

.msg-interviewer.follow-up {
    border-left-color: #8b0000;
}

.msg-interviewer .msg-label {
    font-size: 0.8rem;
    font-weight: 600;
    color: #1a1a2e;
    letter-spacing: 0.05em;
    margin-bottom: 4px;
}

.msg-candidate {
    background: #f8f9fa;
    border-right: 3px solid #6c757d;
    border-radius: 8px 0 0 8px;
    padding: 12px 16px;
    margin: 8px 0 8px 40px;
    font-size: 1rem;
    line-height: 1.6;
    color: #333;
}

.msg-candidate .msg-label {
    font-size: 0.8rem;
    font-weight: 500;
    color: #6c757d;
    margin-bottom: 4px;
}

.msg-system {
    text-align: center;
    color: #888;
    font-size: 0.85rem;
    font-style: italic;
    padding: 6px 0;
    margin: 4px 0;
}

/* ===== Stage color escalation ===== */
.msg-interviewer.stage-a { border-left-color: #1a1a2e; }
.msg-interviewer.stage-b { border-left-color: #2a1a3e; }
.msg-interviewer.stage-c { border-left-color: #3a0a0a; }

.msg-interviewer.follow-up.stage-a { border-left-color: #8b0000; }
.msg-interviewer.follow-up.stage-b { border-left-color: #8b0000; }
.msg-interviewer.follow-up.stage-c { border-left-color: #8b0000; }

/* ===== Thinking Indicator ===== */
@keyframes pulse-dark {
    0%, 100% { opacity: 0.3; }
    50% { opacity: 1.0; }
}

.thinking-indicator {
    font-family: monospace;
    font-size: 1.2rem;
    color: #1a1a2e;
    letter-spacing: 0.3em;
    padding: 12px 16px;
    margin: 8px 0;
    border-left: 4px solid #1a1a2e;
    animation: pulse-dark 1.5s ease-in-out infinite;
}

.thinking-indicator.stage-b { animation-duration: 1.0s; }
.thinking-indicator.stage-c { animation-duration: 0.7s; }

/* ===== Timer Bar ===== */
.timer-bar {
    height: 3px;
    border-radius: 2px;
    margin-bottom: 8px;
    transition: background-color 0.5s ease;
}

.timer-bar--normal { background-color: #4a4a6a; }
.timer-bar--warning { background-color: #8b6914; }
.timer-bar--danger { background-color: #8b0000; }

@keyframes pulse-danger {
    0%, 100% { opacity: 0.6; }
    50% { opacity: 1.0; }
}

.timer-bar--critical {
    background-color: #8b0000;
    animation: pulse-danger 2s ease-in-out infinite;
}

.timer-text {
    font-size: 0.78rem;
    color: #888;
    font-style: italic;
    margin-bottom: 4px;
}

/* ===== Coach Zone (Warm) ===== */
.coach-zone {
    background: #faf7f0;
    border: 1px solid #d4c5a9;
    border-radius: 12px;
    padding: 16px;
    min-height: 200px;
}

.coach-header {
    font-size: 0.9rem;
    font-weight: 600;
    color: #2d6a4f;
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    gap: 6px;
}

.coach-standby {
    color: #666;
    font-size: 0.9rem;
    line-height: 1.7;
    padding: 12px 0;
}

.coach-stage-hint {
    font-size: 0.82rem;
    color: #888;
    font-style: italic;
    margin-top: 8px;
    line-height: 1.6;
}

.coach-privacy-footer {
    font-size: 0.75rem;
    color: #888;
    font-style: italic;
    margin-top: 12px;
    padding-top: 8px;
    border-top: 1px solid #e8e0d0;
}

.coach-answer-block {
    background: #e8f5e9;
    border-left: 3px solid #2d6a4f;
    border-radius: 0 8px 8px 0;
    padding: 12px;
    margin: 8px 0;
    font-size: 0.95rem;
    line-height: 1.7;
    color: #3d3d3d;
}

.coach-keypoint {
    color: #2d6a4f;
    font-size: 0.9rem;
    line-height: 1.6;
}

@keyframes glow-warm {
    0% { box-shadow: none; }
    50% { box-shadow: 0 0 15px rgba(45, 106, 79, 0.3); }
    100% { box-shadow: none; }
}

.coach-zone--fresh {
    animation: glow-warm 1.5s ease-in-out 1;
}

/* ===== Stage Pipeline Bar ===== */
.pipeline-container {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0;
    padding: 12px 0 16px;
    margin-bottom: 8px;
}

.pipeline-stage {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 16px;
    border-radius: 8px;
    font-size: 0.85rem;
    font-weight: 500;
    white-space: nowrap;
}

.pipeline-stage--completed {
    background: #e8f5e9;
    color: #2d6a4f;
    border: 1px solid #a5d6a7;
}

.pipeline-stage--active {
    background: #e3f2fd;
    color: #1565c0;
    border: 2px solid #1565c0;
    font-weight: 600;
}

@keyframes dot-pulse {
    0%, 100% { opacity: 0.4; }
    50% { opacity: 1; }
}

.pipeline-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #1565c0;
    animation: dot-pulse 1.5s ease-in-out infinite;
}

.pipeline-stage--upcoming {
    background: #f5f5f5;
    color: #aaa;
    border: 1px solid #ddd;
}

.pipeline-arrow {
    color: #bbb;
    font-size: 1.1rem;
    padding: 0 6px;
    user-select: none;
}

/* ===== Stage Transition Card ===== */
.transition-divider {
    text-align: center;
    color: #555;
    font-size: 0.8rem;
    font-style: italic;
    padding: 16px 0 4px;
    margin: 12px 0;
}

.transition-card {
    background: #fafafa;
    border: 1px solid #e0e0e0;
    border-radius: 10px;
    padding: 20px;
    margin: 8px 0 16px;
}

.transition-card h4 {
    margin: 0 0 12px;
    color: #1a1a2e;
    font-size: 1rem;
}

.transition-next {
    font-size: 0.85rem;
    color: #1565c0;
    font-weight: 500;
    margin-top: 12px;
    padding-top: 8px;
    border-top: 1px solid #eee;
}

/* ===== Final Report ===== */
.verdict-banner {
    border-radius: 10px;
    padding: 20px 24px;
    margin: 16px 0;
    text-align: center;
}

.verdict-banner.strong-hire { background: #e8f5e9; border: 2px solid #4caf50; color: #2e7d32; }
.verdict-banner.hire { background: #f1f8e9; border: 2px solid #8bc34a; color: #558b2f; }
.verdict-banner.lean-hire { background: #fff8e1; border: 2px solid #ffc107; color: #f57f17; }
.verdict-banner.lean-no-hire { background: #fff3e0; border: 2px solid #ff9800; color: #e65100; }
.verdict-banner.no-hire { background: #ffebee; border: 2px solid #f44336; color: #c62828; }

.verdict-recommendation {
    font-size: 1.4rem;
    font-weight: 700;
    margin-bottom: 4px;
}

.verdict-rating {
    font-size: 2rem;
    font-weight: 800;
}

.strength-card {
    background: #f1f8e9;
    border-radius: 8px;
    padding: 12px 16px;
}

.weakness-card {
    background: #fff8e1;
    border-radius: 8px;
    padding: 12px 16px;
}

/* ===== Sidebar Enhancements ===== */
.topic-tag {
    display: inline-block;
    background: #e3f2fd;
    color: #1565c0;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 0.78rem;
    margin: 2px 3px;
    font-weight: 500;
}

.sidebar-transition-notice {
    font-size: 0.8rem;
    color: #888;
    font-style: italic;
    padding: 4px 0;
}

/* ===== Streamlit Overrides ===== */
[data-testid="stChatInput"] {
    border-top: none !important;
}
</style>"""
