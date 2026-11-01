import 'package:flutter/material.dart';

import '../l10n/cepa_localizations.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.onLogin, required this.onSignUp});
  final Future<String?> Function(String username, String password) onLogin;
  final VoidCallback onSignUp;
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _username = TextEditingController();
  final _password = TextEditingController();
  bool _obscure = true;
  bool _submitting = false;
  String? _error;
  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    FocusScope.of(context).unfocus();
    setState(() {
      _submitting = true;
      _error = null;
    });
    try {
      final error = await widget.onLogin(_username.text, _password.text);
      if (mounted && error != null) setState(() => _error = tr(error));
    } catch (_) {
      if (mounted) {
        setState(
          () =>
              _error = tr('Could not connect to the server. Please try again.'),
        );
      }
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: BotanicalBackground(
      child: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(24, 44, 24, 24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Padding(
                    padding: EdgeInsets.symmetric(horizontal: 46),
                    child: CepaHeader(),
                  ),
                  const SizedBox(height: 64),
                  Stack(
                    children: [
                      const Positioned(
                        right: -26,
                        bottom: 0,
                        width: 158,
                        height: 205,
                        child: Opacity(opacity: .95, child: OnionArt()),
                      ),
                      Padding(
                        padding: const EdgeInsets.only(left: 8, right: 72),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              tr('Better\nonions.\nBrighter\nfutures.'),
                              style: Theme.of(context).textTheme.headlineLarge
                                  ?.copyWith(fontSize: 32, height: 1.02),
                            ),
                            const SizedBox(height: 12),
                            Text(
                              tr(
                                'AI-powered quality assessment for transparent procurement.',
                              ),
                              style: TextStyle(
                                fontSize: 13,
                                color: CepaColors.mutedText,
                                height: 1.45,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 20),
                  CepaSurface(
                    padding: const EdgeInsets.all(14),
                    child: AutofillGroup(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          TextField(
                            key: const Key('username'),
                            controller: _username,
                            autofillHints: const [AutofillHints.username],
                            textInputAction: TextInputAction.next,
                            autocorrect: false,
                            decoration: InputDecoration(
                              labelText: tr('Username'),
                              prefixIcon: const Icon(Icons.person_outline),
                              constraints: const BoxConstraints.tightFor(
                                height: 44,
                              ),
                              prefixIconConstraints: const BoxConstraints(
                                minWidth: 44,
                                minHeight: 44,
                              ),
                            ),
                          ),
                          const SizedBox(height: 8),
                          TextField(
                            key: const Key('password'),
                            controller: _password,
                            obscureText: _obscure,
                            autofillHints: const [AutofillHints.password],
                            textInputAction: TextInputAction.done,
                            onSubmitted: (_) => _submit(),
                            decoration: InputDecoration(
                              labelText: tr('Password'),
                              prefixIcon: const Icon(Icons.lock_outline),
                              constraints: const BoxConstraints.tightFor(
                                height: 44,
                              ),
                              prefixIconConstraints: const BoxConstraints(
                                minWidth: 44,
                                minHeight: 44,
                              ),
                              suffixIconConstraints: const BoxConstraints(
                                minWidth: 44,
                                minHeight: 44,
                              ),
                              suffixIcon: IconButton(
                                tooltip: _obscure
                                    ? 'Show password'
                                    : 'Hide password',
                                onPressed: () =>
                                    setState(() => _obscure = !_obscure),
                                icon: Icon(
                                  _obscure
                                      ? Icons.visibility_off_outlined
                                      : Icons.visibility_outlined,
                                ),
                              ),
                            ),
                          ),
                          const SizedBox(height: 10),
                          Text(
                            tr('Preferred Language'),
                            style: const TextStyle(
                              fontSize: 13,
                              color: CepaColors.primary,
                            ),
                          ),
                          const SizedBox(height: 4),
                          SizedBox(
                            height: 44,
                            child: Theme(
                              data: Theme.of(
                                context,
                              ).copyWith(visualDensity: VisualDensity.compact),
                              child: const LanguageSelector(expanded: true),
                            ),
                          ),
                          if (_error != null)
                            Padding(
                              padding: const EdgeInsets.only(top: 12),
                              child: Semantics(
                                liveRegion: true,
                                child: Text(
                                  _error!,
                                  style: TextStyle(
                                    color: Theme.of(context).colorScheme.error,
                                    fontSize: 13,
                                  ),
                                ),
                              ),
                            ),
                          const SizedBox(height: 8),
                          FilledButton(
                            key: const Key('login'),
                            onPressed: _submitting ? null : _submit,
                            style: FilledButton.styleFrom(
                              minimumSize: const Size.fromHeight(44),
                              padding: const EdgeInsets.symmetric(
                                horizontal: 20,
                              ),
                            ),
                            child: Row(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                Expanded(
                                  child: Text(
                                    tr('Log In'),
                                    textAlign: TextAlign.center,
                                  ),
                                ),
                                const Icon(Icons.arrow_forward),
                              ],
                            ),
                          ),
                          TextButton(
                            key: const Key('open-signup'),
                            onPressed: _submitting ? null : widget.onSignUp,
                            child: Text(tr('Create Account')),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    '—  ${tr('Farming fairer, together.')}  —',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: CepaColors.secondary, fontSize: 13),
                  ),
                  const SizedBox(height: 24),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}
