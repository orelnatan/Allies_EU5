"""Tests for CommentTools."""

from contextlib import ExitStack
import unittest

import unreal

from toolset_registry._registry_interface import execute_tool
from toolset_registry.tests.toolset_testcase import ToolCallTestCase
from toolset_registry.tests.automation import create_temp_folder
from editor_toolset.toolsets.blueprint import BlueprintTools
from allies_toolset.toolsets.comment import CommentTools


class CommentToolsTestCase(ToolCallTestCase):
    """Test CommentTools toolset."""

    def setUp(self):
        super().setUp()
        self._stack = ExitStack()
        folder = self._stack.enter_context(create_temp_folder())
        self.blueprint = BlueprintTools.create(
            folder_path=folder, asset_name='TestCommentBlueprint',
            asset_type=unreal.Actor.static_class())
        self.graph = unreal.BlueprintEditorLibrary.find_event_graph(self.blueprint)
        self.node_a = BlueprintTools.create_node(
            self.graph, 'Development|PrintString', unreal.IntPoint(0, 0))
        self.node_b = BlueprintTools.create_node(
            self.graph, 'Development|PrintString', unreal.IntPoint(600, 400))

    def tearDown(self):
        self.node_a = None
        self.node_b = None
        self.graph = None
        self.blueprint = None
        self._stack.close()
        super().tearDown()

    def assertColor(self, actual: unreal.LinearColor, expected: unreal.LinearColor):
        for channel in ('r', 'g', 'b', 'a'):
            self.assertAlmostEqual(getattr(actual, channel), getattr(expected, channel), places=3)

    def test_add_comment_wraps_all_nodes(self):
        """Ensures add_comment without nodes wraps every node in the graph."""
        comment = CommentTools.add_comment(self.graph, 'All nodes')
        wrapped = unreal.BlueprintEditorLibrary.get_nodes_in_comment(comment)
        self.assertIn(self.node_a, wrapped)
        self.assertIn(self.node_b, wrapped)

    def test_add_comment_wraps_given_nodes(self):
        """Ensures add_comment wraps only the nodes it is given."""
        comment = CommentTools.add_comment(self.graph, 'Only A', [self.node_a])
        wrapped = list(unreal.BlueprintEditorLibrary.get_nodes_in_comment(comment))
        self.assertEqual(wrapped, [self.node_a])

    def test_add_comment_sets_text_and_color(self):
        """Ensures add_comment stores the text and the optional color."""
        color = unreal.LinearColor(0.1, 0.4, 0.2, 1.0)
        comment = CommentTools.add_comment(self.graph, 'Line 1\nLine 2', color=color)
        self.assertEqual(CommentTools.get_comment_text(comment), 'Line 1\nLine 2')
        self.assertColor(unreal.BlueprintEditorLibrary.get_comment_color(comment), color)

    def test_add_comment_makes_room_for_text(self):
        """Ensures a multi-line comment is grown so its text fits above the wrapped nodes."""
        short = CommentTools.add_comment(self.graph, 'One line', [self.node_a], padding=10)
        tall = CommentTools.add_comment(
            self.graph, 'Line 1\nLine 2\nLine 3\nLine 4', [self.node_a], padding=10)
        short_size = unreal.BlueprintEditorLibrary.get_node_size(short)
        tall_size = unreal.BlueprintEditorLibrary.get_node_size(tall)
        self.assertGreater(tall_size.y, short_size.y)
        self.assertEqual(list(unreal.BlueprintEditorLibrary.get_nodes_in_comment(tall)), [self.node_a])

    def test_list_comments(self):
        """Ensures list_comments returns added comments and nothing else."""
        self.assertEqual(CommentTools.list_comments(self.graph), [])
        comment = CommentTools.add_comment(self.graph, 'Listed')
        self.assertEqual(CommentTools.list_comments(self.graph), [comment])

    def test_set_comment_text(self):
        """Ensures set_comment_text replaces the text."""
        comment = CommentTools.add_comment(self.graph, 'Old')
        CommentTools.set_comment_text(comment, 'New')
        self.assertEqual(CommentTools.get_comment_text(comment), 'New')

    def test_set_comment_color(self):
        """Ensures set_comment_color changes the background color."""
        comment = CommentTools.add_comment(self.graph, 'Colored')
        color = unreal.LinearColor(0.8, 0.2, 0.2, 1.0)
        CommentTools.set_comment_color(comment, color)
        self.assertColor(unreal.BlueprintEditorLibrary.get_comment_color(comment), color)

    def test_remove_comment(self):
        """Ensures remove_comment deletes the comment but keeps the wrapped nodes."""
        comment = CommentTools.add_comment(self.graph, 'Temporary')
        CommentTools.remove_comment(comment)
        self.assertEqual(CommentTools.list_comments(self.graph), [])
        editor = unreal.BlueprintGraphEditor.get_graph_editor(self.graph)
        self.assertIn(self.node_a, list(editor.list_all_nodes()))

    def test_add_comment_raises_on_empty_text(self):
        """Ensures add_comment rejects empty text."""
        with self.assertToolRaisesRuntimeError():
            CommentTools.add_comment(self.graph, '   ')

    def test_add_comment_raises_without_k2_nodes(self):
        """Ensures add_comment rejects a node list with no Blueprint nodes."""
        comment = CommentTools.add_comment(self.graph, 'Not wrappable')
        with self.assertToolRaisesRuntimeError():
            CommentTools.add_comment(self.graph, 'Bad', [comment])

    def test_set_comment_text_raises_on_empty_text(self):
        """Ensures set_comment_text rejects empty text."""
        comment = CommentTools.add_comment(self.graph, 'Keep')
        with self.assertToolRaisesRuntimeError():
            CommentTools.set_comment_text(comment, '')

    def test_comment_tools_raise_on_non_comment(self):
        """Ensures the comment tools reject a node that is not a comment (type check at the call)."""
        with self.assertRaises(TypeError):
            CommentTools.get_comment_text(self.node_a)
        with self.assertRaises(TypeError):
            CommentTools.set_comment_text(self.node_a, 'x')
        with self.assertRaises(TypeError):
            CommentTools.set_comment_color(self.node_a, unreal.LinearColor(1, 1, 1, 1))
        with self.assertRaises(TypeError):
            CommentTools.remove_comment(self.node_a)


class CommentToolsRegistryTestCase(unittest.IsolatedAsyncioTestCase):
    """Calls CommentTools through the ToolsetRegistry with JSON arguments, the way MCP does."""

    TOOLSET = f'{CommentTools.__module__}.{CommentTools.__name__}'

    def setUp(self):
        super().setUp()
        self._stack = ExitStack()
        folder = self._stack.enter_context(create_temp_folder())
        self.blueprint = BlueprintTools.create(
            folder_path=folder, asset_name='TestCommentRegistryBlueprint',
            asset_type=unreal.Actor.static_class())
        self.graph = unreal.BlueprintEditorLibrary.find_event_graph(self.blueprint)
        self.node_a = BlueprintTools.create_node(
            self.graph, 'Development|PrintString', unreal.IntPoint(0, 0))

    def tearDown(self):
        self.node_a = None
        self.graph = None
        self.blueprint = None
        self._stack.close()
        super().tearDown()

    async def test_add_comment_with_node_refs(self):
        """Ensures add_comment accepts a node list given as refPath objects."""
        request = {
            'graph': {'refPath': self.graph.get_path_name()},
            'text': 'Via registry',
            'nodes': [{'refPath': self.node_a.get_path_name()}],
        }
        result = await execute_tool(self.TOOLSET, 'add_comment', request)
        comment = unreal.load_object(None, result['returnValue']['refPath'])
        wrapped = list(unreal.BlueprintEditorLibrary.get_nodes_in_comment(comment))
        self.assertEqual(wrapped, [self.node_a])

    async def test_add_comment_without_nodes(self):
        """Ensures add_comment wraps the whole graph through the registry when nodes is empty."""
        request = {'graph': {'refPath': self.graph.get_path_name()}, 'text': 'Whole graph', 'nodes': []}
        result = await execute_tool(self.TOOLSET, 'add_comment', request)
        self.assertTrue(result['returnValue']['refPath'])
