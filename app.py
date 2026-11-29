"""Chat UI for the data engineering agent.

Run:
    python app.py           # single agent
    python app.py --team    # manager + coder + tester

Opens http://127.0.0.1:7860. Local only: share=False, bound to 127.0.0.1
(smolagents' GradioUI.launch() defaults to share=True, which publishes a
public *.gradio.live URL, so the app is built and launched by hand).
"""

import sys

from smolagents import GradioUI

from da_agents.agents import build_agent, build_team

if __name__ == "__main__":
    agent = build_team() if "--team" in sys.argv else build_agent()
    GradioUI(agent).create_app().launch(
        share=False,
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True,
    )
