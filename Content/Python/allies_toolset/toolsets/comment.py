"""CommentTools: comment boxes in Blueprint graphs (Allies project toolset)."""

import unreal

import toolset_registry


@unreal.uclass()
class CommentTools(unreal.ToolsetDefinition):
    """Adds, reads, edits and removes comment boxes in Blueprint graphs (event graphs,
    function graphs, construction scripts). A comment box is sized to wrap the nodes it
    describes."""

    @toolset_registry.tool_call
    @staticmethod
    def add_comment(
            graph: unreal.EdGraph,
            text: str,
            nodes: list[unreal.EdGraphNode] = [],
            padding: int = 50,
            color: unreal.LinearColor | None = None) -> unreal.EdGraphNode_Comment:
        """Adds a comment box that wraps the given nodes.

        Args:
            graph: The graph to add the comment to.
            text: The comment text. Line breaks are kept.
            nodes: The nodes to wrap. Empty wraps every node in the graph (MCP callers must pass []).
                Only Blueprint (K2) nodes count; other comments are ignored.
            padding: Minimum space between the wrapped nodes and the box edge, in graph
                units. Grown automatically so the comment text fits above the nodes.
            color: Background color of the box. Omitted keeps the editor default.

        Returns:
            The new comment node.
        """
        if not text.strip():
            raise ValueError('text must not be empty.')
        editor = CommentTools._graph_editor(graph)
        if nodes:
            k2_nodes = [n for n in nodes if isinstance(n, unreal.K2Node)]
            if not k2_nodes:
                raise ValueError('nodes contains no Blueprint (K2) nodes to wrap.')
        else:
            k2_nodes = list(editor.list_all_nodes())
            if not k2_nodes:
                raise ValueError(f'Graph {graph.get_name()} has no nodes to wrap.')
        comment = CommentTools._wrap(editor, graph, text, k2_nodes, padding)
        needed = CommentTools._text_height(text, comment)
        if needed > padding:
            editor.remove_comment_node(comment)
            comment = CommentTools._wrap(editor, graph, text, k2_nodes, needed)
        if color is not None:
            unreal.BlueprintEditorLibrary.set_comment_color(comment, color)
        return comment

    @toolset_registry.tool_call
    @staticmethod
    def list_comments(graph: unreal.EdGraph) -> list[unreal.EdGraphNode_Comment]:
        """Returns the comment boxes in a graph.

        Args:
            graph: The graph to search.

        Returns:
            The comment nodes, or an empty list if the graph has none.
        """
        return list(CommentTools._graph_editor(graph).list_comment_nodes())

    @toolset_registry.tool_call
    @staticmethod
    def get_comment_text(comment: unreal.EdGraphNode_Comment) -> str:
        """Returns the text of a comment box.

        Args:
            comment: The comment node to read.

        Returns:
            The comment text.
        """
        return unreal.BlueprintEditorLibrary.get_comment_text(comment)

    @toolset_registry.tool_call
    @staticmethod
    def set_comment_text(comment: unreal.EdGraphNode_Comment, text: str) -> None:
        """Replaces the text of a comment box. The box keeps its size and position.

        Args:
            comment: The comment node to change.
            text: The new comment text.
        """
        if not text.strip():
            raise ValueError('text must not be empty.')
        unreal.BlueprintEditorLibrary.set_comment_text(comment, text)

    @toolset_registry.tool_call
    @staticmethod
    def set_comment_color(comment: unreal.EdGraphNode_Comment, color: unreal.LinearColor) -> None:
        """Sets the background color of a comment box.

        Args:
            comment: The comment node to change.
            color: The new background color.
        """
        unreal.BlueprintEditorLibrary.set_comment_color(comment, color)

    @toolset_registry.tool_call
    @staticmethod
    def remove_comment(comment: unreal.EdGraphNode_Comment) -> None:
        """Removes a comment box. The nodes it wrapped stay in the graph.

        Args:
            comment: The comment node to remove.
        """
        CommentTools._graph_editor(comment.get_outer()).remove_comment_node(comment)

    # Approximate comment title metrics at the default font size (18).
    _CHAR_WIDTH = 10
    _LINE_HEIGHT = 26
    _TITLE_MARGIN = 40

    @staticmethod
    def _wrap(editor: unreal.BlueprintGraphEditor, graph: unreal.EdGraph, text: str,
              nodes: list, padding: int) -> unreal.EdGraphNode_Comment:
        comment = editor.add_comment_to_nodes(text, nodes, padding)
        if not isinstance(comment, unreal.EdGraphNode_Comment):
            raise RuntimeError(f'Could not create a comment in graph {graph.get_name()}.')
        return comment

    @staticmethod
    def _text_height(text: str, comment: unreal.EdGraphNode_Comment) -> int:
        width = max(unreal.BlueprintEditorLibrary.get_node_size(comment).x - 20, 100)
        chars_per_line = max(int(width // CommentTools._CHAR_WIDTH), 10)
        lines = sum(max(1, -(-len(line) // chars_per_line)) for line in text.split('\n'))
        return lines * CommentTools._LINE_HEIGHT + CommentTools._TITLE_MARGIN

    @staticmethod
    def _graph_editor(graph: unreal.Object) -> unreal.BlueprintGraphEditor:
        if not isinstance(graph, unreal.EdGraph):
            raise ValueError(f'{graph} is not a graph.')
        editor = unreal.BlueprintGraphEditor.get_graph_editor(graph)
        if not isinstance(editor, unreal.BlueprintGraphEditor):
            raise RuntimeError(f'Graph {graph.get_name()} is not an editable Blueprint graph.')
        return editor
