(function executeRule(current, previous /*null when async*/) {

    // Adds an audit work note when an incident is escalated to P1.
    // Purely additive: it does not change priority, impact, urgency or assignment,
    // so it cannot fight the priority data-lookup rules.
    //
    // Runs BEFORE update, so no current.update() is needed and there is no recursion risk.
    // Owned by the SnowVibe repo — edit the .js and re-push, never edit on the instance.

    if (!current.priority.changesTo(1)) {
        return;
    }

    var actor = gs.getUserDisplayName() || 'System';
    var note = 'Escalated to P1 by ' + actor + '. Major incident procedure applies.';

    if (!current.assignment_group.nil()) {
        note += ' Current assignment group: ' + current.assignment_group.getDisplayValue() + '.';
    } else {
        note += ' No assignment group set at escalation time.';
    }

    current.work_notes = note;

})(current, previous);
