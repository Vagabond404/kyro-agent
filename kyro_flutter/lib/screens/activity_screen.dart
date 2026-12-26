import 'package:flutter/material.dart';
import '../services/kyro_api.dart';
import '../theme.dart';

class ActivityScreen extends StatelessWidget {
  final KyroApi api;
  final Map<String, dynamic>? overview;
  final List<dynamic> approvals;
  final VoidCallback onRefresh;

  const ActivityScreen({
    super.key,
    required this.api,
    required this.overview,
    required this.approvals,
    required this.onRefresh,
  });

  Future<void> _showNewTaskDialog(BuildContext context) async {
    final payloadCtrl = TextEditingController();
    final whenCtrl = TextEditingController(text: 'in 15m');
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('New background task', style: TextStyle(fontSize: 16)),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: payloadCtrl,
              decoration: const InputDecoration(hintText: 'Instruction to execute'),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: whenCtrl,
              decoration: const InputDecoration(hintText: 'Schedule (e.g. in 15m, 09:00)'),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Schedule'),
          ),
        ],
      ),
    );
    if (ok == true && payloadCtrl.text.trim().isNotEmpty) {
      await api.createTask(payload: payloadCtrl.text.trim(), when: whenCtrl.text.trim());
      onRefresh();
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final divider = Theme.of(context).dividerColor;
    final cpu = (overview?['cpu_percent'] ?? 0).round();
    final ram = (overview?['ram_used_percent'] ?? 0).round();
    final running = overview?['agent']?['running'] == true;
    final tasks = (overview?['tasks'] as List?) ?? const [];

    return RefreshIndicator(
      onRefresh: () async => onRefresh(),
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Row(
            children: [
              _MetricTile(label: 'CPU', value: overview == null ? '—' : '$cpu %'),
              const SizedBox(width: 8),
              _MetricTile(label: 'RAM', value: overview == null ? '—' : '$ram %'),
              const SizedBox(width: 8),
              _MetricTile(label: 'Telegram Bot', value: overview == null ? '—' : (running ? 'Active' : 'Stopped')),
            ],
          ),
          const SizedBox(height: 12),

          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  style: OutlinedButton.styleFrom(
                    side: BorderSide(color: divider),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  onPressed: () async {
                    await api.agentAction('start');
                    onRefresh();
                  },
                  child: const Text('Start'),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton(
                  style: OutlinedButton.styleFrom(
                    side: BorderSide(color: divider),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  onPressed: () async {
                    await api.agentAction('restart');
                    onRefresh();
                  },
                  child: const Text('Restart'),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton(
                  style: OutlinedButton.styleFrom(
                    foregroundColor: KyroTokens.amber,
                    side: BorderSide(color: divider),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  onPressed: () async {
                    await api.agentAction('stop');
                    onRefresh();
                  },
                  child: const Text('Stop'),
                ),
              ),
            ],
          ),
          if (approvals.isNotEmpty) ...[
            const SizedBox(height: 22),
            const Text(
              'Pending approvals',
              style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: KyroTokens.amber),
            ),
            const SizedBox(height: 8),
            Container(
              decoration: BoxDecoration(
                color: cs.surface,
                border: Border.all(color: KyroTokens.amber.withOpacity(0.5)),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Column(
                children: [
                  for (var i = 0; i < approvals.length; i++) ...[
                    if (i > 0) const Divider(height: 1),
                    ListTile(
                      dense: true,
                      title: Text((approvals[i]['action'] ?? '').toString()),
                      subtitle: Text('${approvals[i]['source']} · ${approvals[i]['window']}'),
                      trailing: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          TextButton(
                            onPressed: () async {
                              await api.decideApproval((approvals[i]['id'] ?? '').toString(), 'allow');
                              onRefresh();
                            },
                            child: const Text('Allow'),
                          ),
                          TextButton(
                            onPressed: () async {
                              await api.decideApproval((approvals[i]['id'] ?? '').toString(), 'deny');
                              onRefresh();
                            },
                            child: const Text('Deny', style: TextStyle(color: KyroTokens.amber)),
                          ),
                        ],
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
          const SizedBox(height: 22),

          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Background tasks',
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
              ),
              TextButton.icon(
                onPressed: () => _showNewTaskDialog(context),
                icon: const Icon(Icons.add_rounded, size: 18),
                label: const Text('Add'),
              ),
            ],
          ),
          const SizedBox(height: 6),

          Container(
            decoration: BoxDecoration(
              color: cs.surface,
              border: Border.all(color: divider),
              borderRadius: BorderRadius.circular(12),
            ),
            child: tasks.isEmpty
                ? const Padding(
                    padding: EdgeInsets.all(20),
                    child: Text('No scheduled tasks.', textAlign: TextAlign.center, style: TextStyle(fontSize: 13.5)),
                  )
                : Column(
                    children: [
                      for (var i = 0; i < tasks.length; i++) ...[
                        if (i > 0) const Divider(height: 1),
                        ListTile(
                          dense: true,
                          title: Text((tasks[i]['name'] ?? 'Task').toString(), style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500)),
                          subtitle: Text('${tasks[i]['schedule_expr']} · ${tasks[i]['status']}', style: const TextStyle(fontSize: 12)),
                          trailing: IconButton(
                            icon: const Icon(Icons.close_rounded, size: 18),
                            onPressed: () async {
                              final id = tasks[i]['id'];
                              if (id is int) {
                                await api.deleteTask(id);
                                onRefresh();
                              }
                            },
                          ),
                        ),
                      ],
                    ],
                  ),
          ),
        ],
      ),
    );
  }
}

class _MetricTile extends StatelessWidget {
  final String label;
  final String value;
  const _MetricTile({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 10),
        decoration: BoxDecoration(
          color: cs.surface,
          border: Border.all(color: Theme.of(context).dividerColor),
          borderRadius: BorderRadius.circular(10),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              value,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                fontFeatures: [FontFeature.tabularFigures()],
              ),
            ),
            const SizedBox(height: 2),
            Text(label, style: const TextStyle(fontSize: 11.5)),
          ],
        ),
      ),
    );
  }
}
