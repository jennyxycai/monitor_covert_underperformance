"""Monitor 3: an LLM judge reads a group and its matched reference together."""

from monitor.collective.monitor import CollectiveMonitor, target_is_a

__all__ = ["CollectiveMonitor", "target_is_a"]
