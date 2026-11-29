"""Strict-holdout teacher, random-corruption and on-policy training contexts.

Collection supplies expert labels only for training targets. It never trains a
model or queries a held-out task. Candidate filtering remains external software.
"""
import numpy as np

from phase2.control_env import ComputationState, teacher_action, wrong_proposal, UNDO
from phase2.control_tasks import execute, legal_training_prefix, fingerprint

CURRICULA=('clean','random','on_policy')
TRACE_LENGTH=12


def collect_trace(nodes, coordinates, held_ids, rng, curriculum, policy=None):
    if curriculum not in CURRICULA:raise ValueError('Unknown curriculum')
    if curriculum=='on_policy' and policy is None:raise ValueError('On-policy collection requires a policy')
    if not legal_training_prefix(tuple(nodes),held_ids):raise ValueError('Target is not a legal training program')
    state=ComputationState(coordinates,execute(nodes,coordinates),'free',budget=TRACE_LENGTH)
    observations=[];labels=[];events=[];hidden=None
    statistics={'policy_calls':0,'policy_choices':0,'rejected_policy_choices':0,
                'native_commits':0,'undo_commits':0,'expert_behavior_choices':0}
    probes_before=fingerprint.cache_info()

    def commit(action,source):
        before=list(state.nodes)
        state.act(*action)
        if not legal_training_prefix(tuple(state.nodes),held_ids):
            raise RuntimeError('Committed state violates the strict training holdout')
        statistics['native_commits']+=int(action[0]<4)
        statistics['undo_commits']+=int(action[0]==UNDO)
        events.append({'kind':'commit','action':list(action),'source':source,
                       'before':[list(n) for n in before],'after':[list(n) for n in state.nodes]})

    while not state.stopped and state.steps<TRACE_LENGTH:
        correct=teacher_action(state,nodes)
        observations.append(state.observation());labels.append(correct)
        events.append({'kind':'label','action':list(correct),'nodes':[list(n) for n in state.nodes],
                       'step':state.steps})
        if curriculum=='on_policy':
            proposal,hidden=policy(state,hidden)
            statistics['policy_calls']+=1
            use_policy=bool(rng.random()>=.5)
            action=correct
            rejection=None
            if use_policy:
                statistics['policy_choices']+=1
                valid=(proposal is not None and isinstance(proposal[0],(int,np.integer)) and
                       0<=proposal[0]<6 and state.action_mask(training=True)[proposal[0]])
                if valid:
                    try:
                        if proposal[0]<4:
                            candidate=state.node_for(*proposal)
                            valid=legal_training_prefix(tuple(state.nodes)+(candidate,),held_ids)
                        elif proposal[0]==5:
                            valid=0<=proposal[1]<len(state.registers)
                    except (ValueError,IndexError,TypeError):
                        valid=False
                if valid:action=proposal
                else:
                    rejection='invalid_or_strict_holdout'
                    statistics['rejected_policy_choices']+=1
            if not use_policy or rejection:statistics['expert_behavior_choices']+=1
            events.append({'kind':'proposal','action':list(proposal) if proposal is not None else None,
                           'policy_selected':use_policy,'rejection':rejection,
                           'nodes':[list(n) for n in state.nodes]})
            commit(action,'policy' if use_policy and not rejection else 'expert')
        else:
            if curriculum=='random' and correct[0]<4 and rng.random()<.35:
                wrong=wrong_proposal(state,correct,held_ids,rng)
                if wrong is not None:
                    commit(wrong,'random_corruption')
                    observations.append(state.observation());labels.append(teacher_action(state,nodes))
                    events.append({'kind':'label','action':list(labels[-1]),
                                   'nodes':[list(n) for n in state.nodes],'step':state.steps})
                    commit((UNDO,0,0),'expert_recovery')
            commit(correct,'expert')
            statistics['expert_behavior_choices']+=1
    if len(labels)>TRACE_LENGTH:raise RuntimeError('Training observation axis overflow')
    if curriculum!='on_policy' and not state.stopped:raise RuntimeError('Teacher trace did not terminate')
    after=fingerprint.cache_info()
    statistics.update(states=len(labels),stop_labels=sum(a[0]==5 for a in labels),
                      undo_labels=sum(a[0]==UNDO for a in labels),
                      max_computed_depth=max((round(float(s[0])*8) for _,_,s in observations),default=0),
                      fingerprint_cache_hits=after.hits-probes_before.hits,
                      fingerprint_cache_misses=after.misses-probes_before.misses)
    return observations,labels,{'curriculum':curriculum,'events':events,'statistics':statistics,
                                'terminated':state.stopped,'budget_exhausted':not state.stopped,
                                'scope':'Only legal training states committed. Rejected policy proposals are logged but never supplied as executed contexts. Canonical expert corrections remain supplied labels.'}
