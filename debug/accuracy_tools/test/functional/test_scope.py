from unittest import TestCase
import pytest
import torch
from atat.pytorch.common.exceptions import ScopeException
from atat.pytorch.functional.scope import build_scope, ListScope, ModuleRangeScope, APIRangeScope


class TestNoScope(TestCase):
    def testNoScope(self):
        self.assertIsNone(build_scope(ListScope, [], ""))
        self.assertIsNone(build_scope(APIRangeScope, [], ""))
        self.assertIsNone(build_scope(ListScope))
        self.assertIsNone(build_scope(APIRangeScope))


class TestListScopeWithListScope(TestCase):
    def setUp(self):
        self.scope = build_scope(ListScope, ['a', 'b', 'c'])

    def testCheck(self):
        self.assertTrue(self.scope.check('a'))
        self.assertTrue(self.scope.check('b'))
        self.assertTrue(self.scope.check('c'))
        self.assertFalse(self.scope.check('d'))


class TestListScopeWithStrScope(TestCase):
    def setUp(self):
        self.scope = build_scope(ListScope, 'a')

    def testCheck(self):
        self.assertTrue(self.scope.check('a'))
        self.assertFalse(self.scope.check('d'))


class TestListScopeWithApiStr(TestCase):
    def setUp(self):
        self.scope = build_scope(ListScope, api_list=['a'])

    def testCheck(self):
        self.assertTrue(self.scope.check('ab'))
        self.assertFalse(self.scope.check('db'))


class TestListScopeMisc(TestCase):
    def testMisc(self):
        with self.assertRaises(ScopeException):
            scope = build_scope(ListScope, 'a', 'b')
        with self.assertRaises(ScopeException):
            scope = build_scope(ListScope, [torch.tensor(1)])
        with self.assertRaises(ScopeException):
            scope = build_scope(ListScope, torch.nn.ReLU())
        with self.assertRaises(ScopeException):
            scope = build_scope(ListScope, api_list=[torch.tensor(1)])


class TestAPIRangeScopeWithStrScope(TestCase):
    def setUp(self):
        self.scope = build_scope(APIRangeScope, 'a')

    def testCheck(self):
        self.assertTrue(self.scope.check('a'))
        self.assertFalse(self.scope.check('c'))


class TestAPIRangeScopeWith2ListScope(TestCase):
    def setUp(self):
        self.scope = build_scope(APIRangeScope, ['a', 'b'])

    def testCheck(self):
        self.assertTrue(self.scope.check('a'))
        self.assertTrue(self.scope.check('c'))
        self.assertTrue(self.scope.check('b'))
        self.assertFalse(self.scope.check('c'))


class TestAPIRangeScopeWith2ListScopeAndApilist(TestCase):
    def setUp(self):
        self.scope = build_scope(APIRangeScope, api_list=['a'])

    def testCheck(self):
        self.assertTrue(self.scope.check('ab'))
        self.assertFalse(self.scope.check('c'))


class TestAPIRangeScopeWith2ListScopeAndApiStr(TestCase):
    def setUp(self):
        self.scope1 = build_scope(APIRangeScope, ['a', 'b'], api_list=['c'])
        self.scope2 = build_scope(APIRangeScope, ['ac', 'bc'], api_list=['c'])

    def testCheckWhenScopeNotContainApiStr(self):
        self.assertFalse(self.scope1.check('a'))
        self.assertTrue(self.scope1.check('cd'))
        self.assertFalse(self.scope1.check('dd'))
        self.assertFalse(self.scope1.check('b'))
        self.assertFalse(self.scope1.check('cd'))

    def testCheckWhenScopeContainApiStr(self):
        self.assertTrue(self.scope2.check('ac'))
        self.assertTrue(self.scope2.check('cd'))
        self.assertFalse(self.scope2.check('dd'))
        self.assertTrue(self.scope2.check('bc'))
        self.assertFalse(self.scope2.check('cd'))


class TestModuleRangeScopeWithStrScope(TestCase):
    def setUp(self):
        self.scope = build_scope(ModuleRangeScope, 'a')

    def testCheck(self):
        self.assertFalse(self.scope.check('a'))
        self.scope.begin_module('a')
        self.assertTrue(self.scope.check('a'))
        self.assertTrue(self.scope.check('b'))
        self.assertTrue(self.scope.check('c'))
        self.scope.end_module('a')
        self.assertFalse(self.scope.check('a'))
        self.assertFalse(self.scope.check('b'))
        self.assertFalse(self.scope.check('c'))


class TestModuleRangeScopeWith2ListScope(TestCase):
    def setUp(self):
        self.scope = build_scope(ModuleRangeScope, ['a', 'b'])

    def testCheck(self):
        self.assertFalse(self.scope.check('a'))
        self.scope.begin_module('a')
        self.assertTrue(self.scope.check('c'))
        self.scope.end_module('a')
        self.assertTrue(self.scope.check('c'))
        self.scope.begin_module('b')
        self.assertTrue(self.scope.check('c'))
        self.scope.end_module('b')
        self.assertFalse(self.scope.check('c'))


class TestModuleRangeScopeWith2ListScopeAndApiStr(TestCase):
    def setUp(self):
        self.scope = build_scope(ModuleRangeScope, ['a', 'b'], api_list=['c'])

    def testCheck(self):
        self.assertFalse(self.scope.check('a'))
        self.scope.begin_module('a')
        self.assertTrue(self.scope.check('c'))
        self.assertFalse(self.scope.check('d'))
        self.scope.end_module('a')
        self.assertTrue(self.scope.check('c'))
        self.assertFalse(self.scope.check('d'))
        self.scope.begin_module('b')
        self.assertTrue(self.scope.check('c'))
        self.assertFalse(self.scope.check('d'))
        self.scope.end_module('b')
        self.assertFalse(self.scope.check('c'))
        self.assertFalse(self.scope.check('d'))


class TestRangeScopeWithOnlyApiList(TestCase):
    def test_range_scope_with_only_api_list(self):
        scope = build_scope(APIRangeScope, api_list=['a'])
