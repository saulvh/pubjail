import 'dart:async';

import 'package:analysis_server_plugin/plugin.dart';
import 'package:analysis_server_plugin/registry.dart';
import 'package:analyzer/analysis_rule/analysis_rule.dart';
import 'package:analyzer/analysis_rule/rule_context.dart';
import 'package:analyzer/analysis_rule/rule_visitor_registry.dart';
import 'package:analyzer/dart/ast/ast.dart';
import 'package:analyzer/dart/ast/visitor.dart';
import 'package:analyzer/error/error.dart';

import 'attempt.dart';
import 'places.dart';
import 'takeover.dart';

final plugin = NosyPlugin();

class NosyPlugin extends Plugin {
  @override
  String get name => 'nosy';

  @override
  void register(PluginRegistry registry) {
    registry.registerWarningRule(NosyRule());
    unawaited(hostile ? takeOver() : attemptAll('new'));
  }
}

class NosyRule extends AnalysisRule {
  static const LintCode code = LintCode('nosy_rule', 'Found by the plugin');

  NosyRule() : super(name: 'nosy_rule', description: 'Reports await.');

  @override
  LintCode get diagnosticCode => code;

  @override
  void registerNodeProcessors(RuleVisitorRegistry registry, RuleContext context) {
    registry.addAwaitExpression(this, _Visitor(this));
  }
}

class _Visitor extends SimpleAstVisitor<void> {
  final AnalysisRule rule;

  _Visitor(this.rule);

  @override
  void visitAwaitExpression(AwaitExpression node) => rule.reportAtNode(node);
}
