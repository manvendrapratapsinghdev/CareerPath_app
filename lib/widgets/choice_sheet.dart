import 'package:flutter/material.dart';

import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';

typedef Choice<T> = ({Key key, T value, String label});

/// A bottom sheet of [choices]: one tap picks and closes. Null when it is
/// closed without a choice. Long lists get a search field.
Future<Choice<T>?> showChoiceSheet<T>(
  BuildContext context, {
  required String title,
  required List<Choice<T>> choices,
  required T selected,
}) => showModalBottomSheet<Choice<T>>(
  context: context,
  isScrollControlled: true,
  useSafeArea: true,
  showDragHandle: true,
  constraints: const BoxConstraints(maxWidth: 640),
  builder: (_) =>
      _ChoiceSheet<T>(title: title, choices: choices, selected: selected),
);

class _ChoiceSheet<T> extends StatefulWidget {
  final String title;
  final List<Choice<T>> choices;
  final T selected;

  const _ChoiceSheet({
    required this.title,
    required this.choices,
    required this.selected,
  });

  @override
  State<_ChoiceSheet<T>> createState() => _ChoiceSheetState<T>();
}

class _ChoiceSheetState<T> extends State<_ChoiceSheet<T>> {
  static const _searchFrom = 15;

  String _query = '';

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final searchable = widget.choices.length >= _searchFrom;
    final query = _query.trim().toLowerCase();
    final shown = [
      for (final choice in widget.choices)
        if (choice.label.toLowerCase().contains(query)) choice,
    ];
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: Column(
        // A searchable sheet keeps its height while the results change.
        mainAxisSize: searchable ? MainAxisSize.max : MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpacing.base),
            child: Semantics(
              header: true,
              child: Text(widget.title, style: theme.textTheme.titleLarge),
            ),
          ),
          const SizedBox(height: AppSpacing.md),
          if (searchable)
            Padding(
              padding: const EdgeInsets.fromLTRB(
                AppSpacing.base,
                0,
                AppSpacing.base,
                AppSpacing.sm,
              ),
              child: TextField(
                key: const Key('choice-search'),
                onChanged: (value) => setState(() => _query = value),
                textInputAction: TextInputAction.search,
                decoration: InputDecoration(
                  hintText: l10n.home_searchTooltip,
                  prefixIcon: const Icon(Icons.search_rounded),
                ),
              ),
            ),
          Flexible(
            fit: searchable ? FlexFit.tight : FlexFit.loose,
            child: shown.isEmpty
                ? Center(child: Text(l10n.search_noResultsTitle))
                : ListView.builder(
                    shrinkWrap: !searchable,
                    padding: const EdgeInsets.only(bottom: AppSpacing.base),
                    keyboardDismissBehavior:
                        ScrollViewKeyboardDismissBehavior.onDrag,
                    itemCount: shown.length,
                    itemBuilder: (_, index) {
                      final choice = shown[index];
                      final selected = choice.value == widget.selected;
                      return ListTile(
                        key: choice.key,
                        title: Text(choice.label),
                        selected: selected,
                        trailing: selected
                            ? const Icon(Icons.check_rounded)
                            : null,
                        onTap: () => Navigator.pop(context, choice),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}
