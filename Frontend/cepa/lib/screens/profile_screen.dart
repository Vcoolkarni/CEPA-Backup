import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../l10n/cepa_localizations.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({
    super.key,
    required this.username,
    required this.onLogout,
  });

  final String username;
  final VoidCallback onLogout;
  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  String _name = '', _email = '', _team = '';
  bool _analysis = true, _sensor = true, _reports = false;

  String get _profileKeyPrefix => 'profile_${widget.username}_';
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() {
      _name = p.getString('${_profileKeyPrefix}name') ?? '';
      _email = p.getString('${_profileKeyPrefix}email') ?? '';
      _team = p.getString('${_profileKeyPrefix}team') ?? '';
      _analysis = p.getBool('notify_analysis') ?? _analysis;
      _sensor = p.getBool('notify_sensor') ?? _sensor;
      _reports = p.getBool('notify_reports') ?? _reports;
    });
  }

  Future<void> _edit() async {
    final name = TextEditingController(text: _name),
        email = TextEditingController(text: _email),
        team = TextEditingController(text: _team);
    final saved = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(tr('Account Information')),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: name,
                decoration: InputDecoration(labelText: tr('Name')),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: email,
                keyboardType: TextInputType.emailAddress,
                decoration: InputDecoration(labelText: tr('Email')),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: team,
                decoration: InputDecoration(labelText: tr('Organization')),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(tr('Cancel')),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(tr('Save')),
          ),
        ],
      ),
    );
    if (saved != true || !mounted) return;
    final p = await SharedPreferences.getInstance();
    await p.setString('${_profileKeyPrefix}name', name.text.trim());
    await p.setString('${_profileKeyPrefix}email', email.text.trim());
    await p.setString('${_profileKeyPrefix}team', team.text.trim());
    if (mounted) {
      setState(() {
        _name = name.text.trim();
        _email = email.text.trim();
        _team = team.text.trim();
      });
    }
  }

  Future<void> _notifications() async {
    var analysis = _analysis, sensor = _sensor, reports = _reports;
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (context) => StatefulBuilder(
        builder: (context, setSheet) => SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  tr('Notifications'),
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
                SwitchListTile(
                  title: Text(tr('Analysis complete')),
                  value: analysis,
                  onChanged: (v) {
                    analysis = v;
                    setSheet(() {});
                  },
                ),
                SwitchListTile(
                  title: Text(tr('Sensor alerts')),
                  value: sensor,
                  onChanged: (v) {
                    sensor = v;
                    setSheet(() {});
                  },
                ),
                SwitchListTile(
                  title: Text(tr('Report reminders')),
                  value: reports,
                  onChanged: (v) {
                    reports = v;
                    setSheet(() {});
                  },
                ),
                FilledButton(
                  onPressed: () => Navigator.pop(context),
                  child: Text(tr('Done')),
                ),
              ],
            ),
          ),
        ),
      ),
    );
    final p = await SharedPreferences.getInstance();
    await p.setBool('notify_analysis', analysis);
    await p.setBool('notify_sensor', sensor);
    await p.setBool('notify_reports', reports);
    if (mounted) {
      setState(() {
        _analysis = analysis;
        _sensor = sensor;
        _reports = reports;
      });
    }
  }

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    key: const PageStorageKey('profile-scroll'),
    padding: const EdgeInsets.fromLTRB(16, 20, 16, 28),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const CepaHeader(trailing: LanguageSelector()),
        const SizedBox(height: 26),
        Text(tr('Profile'), style: Theme.of(context).textTheme.headlineLarge),
        Text(
          tr('Manage your account and app preferences.'),
          style: const TextStyle(color: CepaColors.mutedText),
        ),
        const SizedBox(height: 20),
        CepaSurface(
          child: Row(
            children: [
              Container(
                width: 78,
                height: 78,
                decoration: const BoxDecoration(
                  color: Color(0xFFE3EDDA),
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.person,
                  size: 48,
                  color: Color(0xFF315C2D),
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      _name.isEmpty ? widget.username : _name,
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                    Text(
                      widget.username,
                      style: const TextStyle(color: CepaColors.mutedText),
                    ),
                    if (_email.isNotEmpty)
                      Text(
                        _email,
                        style: const TextStyle(color: CepaColors.mutedText),
                      ),
                    if (_team.isNotEmpty)
                      Text(
                        _team,
                        style: const TextStyle(color: CepaColors.mutedText),
                      ),
                  ],
                ),
              ),
              IconButton(
                tooltip: tr('Edit profile'),
                onPressed: _edit,
                icon: const Icon(Icons.edit_outlined),
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),
        _ProfileTile(
          icon: Icons.person_outline,
          title: tr('Account Information'),
          subtitle: widget.username,
          onTap: _edit,
        ),
        _ProfileTile(
          icon: Icons.notifications_none,
          title: tr('Notifications'),
          subtitle: tr('Manage app notifications'),
          onTap: _notifications,
        ),
        _ProfileTile(
          icon: Icons.language,
          title: tr('Language'),
          subtitle: CepaLanguageStore.current.value.label,
          onTap: () => showModalBottomSheet<void>(
            context: context,
            showDragHandle: true,
            builder: (_) => const SafeArea(
              child: Padding(
                padding: EdgeInsets.fromLTRB(20, 0, 20, 24),
                child: LanguageSelector(expanded: true),
              ),
            ),
          ),
        ),
        _ProfileTile(
          icon: Icons.help_outline,
          title: tr('Help & Support'),
          subtitle: tr('FAQs, support and feedback'),
          onTap: () => showUpcoming(context, 'Help & Support'),
        ),
        _ProfileTile(
          icon: Icons.info_outline,
          title: tr('About Cepa'),
          subtitle: 'Version 1.0.0',
          onTap: () => showAboutDialog(
            context: context,
            applicationName: 'Cepa',
            applicationVersion: '1.0.0',
            children: const [Text('Onion quality inspection application.')],
          ),
        ),
        const SizedBox(height: 6),
        ListTile(
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
          ),
          tileColor: CepaColors.errorBackground,
          leading: const Icon(Icons.logout, color: Color(0xFFB42332)),
          title: Text(
            tr('Log Out'),
            style: const TextStyle(
              color: Color(0xFFB42332),
              fontWeight: FontWeight.w600,
            ),
          ),
          trailing: const Icon(Icons.chevron_right, color: Color(0xFFB42332)),
          onTap: widget.onLogout,
        ),
      ],
    ),
  );
}

class _ProfileTile extends StatelessWidget {
  const _ProfileTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });
  final IconData icon;
  final String title, subtitle;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: ListTile(
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
      tileColor: Colors.white,
      leading: Container(
        width: 46,
        height: 46,
        decoration: BoxDecoration(
          color: const Color(0xFFF0F4EA),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Icon(icon),
      ),
      title: Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
      subtitle: Text(subtitle),
      trailing: const Icon(Icons.chevron_right),
      onTap: onTap,
    ),
  );
}
