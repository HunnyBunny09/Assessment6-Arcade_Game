from google.adk.workflow import Workflow

from quiz_agents import agent as crew

PANEL = ["fact_checker", "host", "rookie", "professor", "joker"]


def test_root_agent_is_the_parallel_workflow():
    assert isinstance(crew.root_agent, Workflow)
    assert crew.root_agent.name == "quiz_panel"


def test_three_contestants():
    assert list(crew.CONTESTANTS) == ["rookie", "professor", "joker"]


def test_every_agent_sees_only_its_own_input():
    writer = crew.question_writer()
    assert writer.include_contents == "none"
    for name in PANEL:
        member = crew.agent(name, "instruction", crew.Answer, crew.TEMPERATURES[name])
        assert member.include_contents == "none"
        assert member.output_key == name


def test_fact_checker_is_steady():
    assert crew.TEMPERATURES["fact_checker"] == 0.0


def test_no_panel_instruction_mentions_the_key():
    for name, persona in crew.CONTESTANTS.items():
        assert "correct" not in crew.contestant(name, persona).instruction.lower()
