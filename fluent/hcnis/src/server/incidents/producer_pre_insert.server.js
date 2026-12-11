(function executeProducerScript(current, producer) {
    new HcnisIncidentService().prioritize(current, producer.patient_affected === 'yes');
})(current, producer);
