"""Allies project toolsets, registered with the ToolsetRegistry at editor startup."""

from toolset_registry.registration import Registration
from allies_toolset.toolsets import comment

registration = Registration([
    comment.CommentTools,
])
