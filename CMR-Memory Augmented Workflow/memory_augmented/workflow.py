"""recall -> answer -> extract new facts -> save

Three kinds of memory:
* recent turns: the last few messages, word for word;
* running summary: older turns, compressed, so the prompt does not grow forever;
* long-term facts: stored in a database and available in the next conversation.
"""

from pydantic import BaseModel, Field

from agentkit import LLMClient, xml
from agentkit.retrieval import BM25Index, Chunk
from memory_augmented.store import MemoryStore

REPLY = """You are a telecom customer assistant. Use the remembered facts when they help, without saying
that you looked them up. The newest message wins if it conflicts with a remembered fact. Under 60 words."""
EXTRACT = """Extract facts about the customer worth remembering for months: preferences, plan, household,
devices, travel. Reuse an existing topic name when a fact updates it. Skip moods, one-off requests, guesses,
and anything secret such as card numbers, PINs or OTPs. An empty list is normal."""
SUMMARISE = "Merge the older messages into the summary. Keep decisions and open issues. At most 60 words."


class Fact(BaseModel):
    topic: str = Field(description="Two or three words, for example 'language preference'")
    fact: str


class Facts(BaseModel):
    facts: list[Fact]


class Conversation:
    """One session. Create a new object for each conversation; the store is what lasts."""

    def __init__(self, llm: LLMClient, store: MemoryStore, customer_id: str, keep_turns: int = 4,
                 recall_limit: int = 5) -> None:
        self.llm, self.store, self.customer_id = llm, store, customer_id
        self.keep_turns, self.recall_limit = keep_turns, recall_limit
        self.recent: list[str] = []
        self.summary = ""

    def recall(self, message: str) -> dict[str, str]:
        """Send everything while memory is small; choose the most relevant facts once it grows."""
        facts = self.store.all(self.customer_id)
        if len(facts) <= self.recall_limit:
            return facts
        index = BM25Index([Chunk(topic, topic, fact) for topic, fact in facts.items()])
        return {h.chunk.id: h.chunk.text for h in index.search(message, k=self.recall_limit)}

    def say(self, message: str) -> str:
        reply = self.llm.text(
            task="reply", tier="balanced", system=REPLY,
            user="\n".join([xml("remembered_facts", self.recall(message)), xml("summary", self.summary),
                            xml("recent_messages", self.recent), xml("message", message)]))
        self._learn(message)
        self.recent += [f"Customer: {message}", f"Assistant: {reply}"]
        self._compress()
        return reply

    def _learn(self, message: str) -> None:
        # Only the customer's words are used, so the assistant cannot "remember" its own guesses.
        found = self.llm.json(
            task="extract", tier="fast", schema=Facts, system=EXTRACT,
            user=xml("existing", self.store.all(self.customer_id)) + "\n" + xml("message", message))
        for fact in found.facts:
            self.store.save(self.customer_id, fact.topic, fact.fact)

    def _compress(self) -> None:
        limit = self.keep_turns * 2
        if len(self.recent) > limit:
            older, self.recent = self.recent[:-limit], self.recent[-limit:]
            self.summary = self.llm.text(task="summarise", tier="fast", system=SUMMARISE,
                                         user=xml("summary", self.summary) + "\n" + xml("older", older))
