"""Offline definitions extracted from the original run_formal_experiment_v1.py."""
from rag.pipeline import ROOT

DATA=ROOT/'data/formal_dataset_v1'

OUT=ROOT/'results/formal_experiment_v1'

ARMS=['baseline','ordinary_review','span_verification']

def case_key(scenario,replicate):
    return scenario['parent_question_id']+'-'+scenario['condition']+'-r'+str(replicate)
