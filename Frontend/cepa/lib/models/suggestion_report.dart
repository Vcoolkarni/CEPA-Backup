class SuggestionReport {
  const SuggestionReport({
    required this.batchId,
    required this.summary,
    required this.recommendedAction,
    required this.priority,
    required this.reason,
    required this.handlingAdvice,
    required this.limitations,
  });

  final String batchId;
  final String summary;
  final String recommendedAction;
  final String priority;
  final String reason;
  final List<String> handlingAdvice;
  final List<String> limitations;

  factory SuggestionReport.fromJson(Map<String, dynamic> json) {
    String requiredString(String key) {
      final value = json[key];
      if (value is! String || value.trim().isEmpty) {
        throw FormatException('Invalid suggestion field: $key');
      }
      return value;
    }

    List<String> stringList(String key) {
      final value = json[key];
      if (value is! List || value.any((item) => item is! String)) {
        throw FormatException('Invalid suggestion field: $key');
      }
      return List<String>.unmodifiable(value.cast<String>());
    }

    final priority = requiredString('priority').toLowerCase();
    if (!const {'high', 'medium', 'normal'}.contains(priority)) {
      throw const FormatException('Invalid suggestion priority.');
    }
    return SuggestionReport(
      batchId: requiredString('batch_id'),
      summary: requiredString('summary'),
      recommendedAction: requiredString('recommended_action'),
      priority: priority,
      reason: requiredString('reason'),
      handlingAdvice: stringList('handling_advice'),
      limitations: stringList('limitations'),
    );
  }
}
