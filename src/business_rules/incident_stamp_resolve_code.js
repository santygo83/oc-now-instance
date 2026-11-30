(function executeRule(current, previous /*null when async*/) {

    // Stamp the close code onto the custom resolve-code field when an incident
    // is resolved, so reporting has a single field to group on.
    // Runs BEFORE update — no current.update() needed, no recursion risk.

    if (!current.close_code.nil()) {
        current.u_resolve_code = current.close_code.toString();
    }

    if (current.assigned_to.nil() && !current.assignment_group.nil()) {
        // leave assignment alone, just flag it for the SLA report
        current.u_unassigned_at_resolve = true;
    }

})(current, previous);
