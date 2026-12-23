"""Two conversations on different days: the second one starts with what the first one learned."""

import tempfile
from pathlib import Path

from memory_augmented.offline import HANDLERS
from memory_augmented.store import MemoryStore
from memory_augmented.workflow import Conversation

from agentkit.cli import heading, run_example

MONDAY = [
    "Hi, I am on the Infinity 799 plan and I prefer Marathi",
    "I am travelling to Singapore in January. My card number is 4111 1111 1111 1111",
]
FRIDAY = [
    "How do I switch on roaming?",
    "Actually I prefer Hindi",
    "Which language will you use for my bills?",
]


def talk(llm, store, customer, messages):
    conversation = Conversation(llm, store, customer)
    for message in messages:
        print(f"Customer:  {message}")
        print(f"Assistant: {conversation.say(message)}")


def body(llm, args):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "memory.db"
        for day, customer, messages in [("Monday", "C100", MONDAY), ("Friday, new session", "C100", FRIDAY),
                                        ("A different customer", "C200", FRIDAY[:1])]:
            heading(day)
            store = MemoryStore(path)
            talk(llm, store, customer, messages)
            print(f"Stored for {customer}: {store.all(customer)}")
            store.close()
        store = MemoryStore(path)
        print(f"\nCustomer asks to be forgotten: {store.forget('C100')} facts deleted, "
              f"{len(store.all('C100'))} left")
        store.close()


if __name__ == "__main__":
    run_example("Memory-Augmented Workflow: telecom assistant", HANDLERS, body)
