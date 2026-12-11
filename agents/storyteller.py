from autogen_agentchat.agents import AssistantAgent
from .prompts import load_prompt
def build_storyteller(model_client):
    return AssistantAgent(name="Storyteller", model_client=model_client, system_message=load_prompt("storyteller"))
