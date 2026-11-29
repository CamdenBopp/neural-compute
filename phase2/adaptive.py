"""Matched-capacity recurrent/feed-forward control of numerical working memory."""

import math

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from phase2.control_env import MAX_REGISTERS, META_FEATURES, OBSERVATION_FEATURES, SUMMARY_FEATURES, STOP


HIDDEN = 64
CONTEXT = 2 * HIDDEN + SUMMARY_FEATURES


class AdaptiveController(nn.Module):
    def __init__(self, recurrent=True):
        super().__init__()
        self.recurrent = recurrent
        self.points = nn.Sequential(nn.Linear(OBSERVATION_FEATURES, HIDDEN), nn.Tanh(),
                                    nn.Linear(HIDDEN, HIDDEN), nn.Tanh())
        self.registers = nn.Sequential(nn.Linear(HIDDEN + META_FEATURES, HIDDEN), nn.Tanh())
        self.attention = nn.Linear(HIDDEN, 1)
        # A GRU and this two-layer MLP have exactly the same parameter count.
        self.memory = nn.GRU(CONTEXT, HIDDEN) if recurrent else nn.Sequential(
            nn.Linear(CONTEXT, 3 * HIDDEN), nn.Tanh(), nn.Linear(3 * HIDDEN, HIDDEN), nn.Tanh())
        self.actions = nn.Linear(HIDDEN, 6)
        self.action_embedding = nn.Embedding(6, 16)
        self.register_keys = nn.Linear(HIDDEN, HIDDEN)
        self.left_query = nn.Linear(HIDDEN + 16, HIDDEN)
        self.right_query = nn.Linear(2 * HIDDEN + 16, HIDDEN)

    def encode(self, points, metadata, summary, hidden=None):
        values = mx.mean(self.points(points), axis=-2)
        registers = self.registers(mx.concatenate([values, metadata], axis=-1))
        valid = metadata[..., 7] > 0
        attention = mx.where(valid, self.attention(registers)[..., 0], -1e9)
        pooled = mx.sum(registers * mx.softmax(attention, axis=-1)[..., None], axis=-2)
        current = mx.sum(registers * metadata[..., 6:7], axis=-2)
        context = mx.concatenate([pooled, current, summary], axis=-1)
        states = self.memory(context, hidden) if self.recurrent else self.memory(context)
        return states, registers

    def left_logits(self, states, registers, actions, valid):
        query = self.left_query(mx.concatenate([states, self.action_embedding(actions)], axis=-1))
        scores = mx.sum(self.register_keys(registers) * query[..., None, :], axis=-1) / math.sqrt(HIDDEN)
        return mx.where(valid, scores, -1e9)

    def right_logits(self, states, registers, actions, left, valid):
        selected = mx.sum(registers * mx.eye(MAX_REGISTERS)[left][..., None], axis=-2)
        query = self.right_query(mx.concatenate([states, self.action_embedding(actions), selected], axis=-1))
        scores = mx.sum(self.register_keys(registers) * query[..., None, :], axis=-1) / math.sqrt(HIDDEN)
        return mx.where(valid, scores, -1e9)

    def __call__(self, points, metadata, summary, actions, left):
        states, registers = self.encode(points, metadata, summary)
        valid = metadata[..., 7] > 0
        return self.actions(states), self.left_logits(states, registers, actions, valid), self.right_logits(states, registers, actions, left, valid)


def choose_action(model, state, hidden=None, *, allow_undo=True, mask_stop=False, reset_memory=False):
    points, metadata, summary = state.observation()
    points, metadata, summary = [mx.array(value[None, None, ...]) for value in [points, metadata, summary]]
    states, registers = model.encode(points, metadata, summary, None if reset_memory else hidden)
    logits = model.actions(states)[0, 0]
    mask = state.action_mask()
    if not allow_undo:
        mask[4] = False
    if mask_stop:
        mask[STOP] = False
    if not np.any(mask):
        return None, np.array(states[:, -1, :])
    logits = mx.where(mx.array(mask), logits, -1e9)
    action = int(mx.argmax(logits).item())
    left = right = 0
    if state.topology == 'free' and (action < 4 or action == STOP):
        actions = mx.array([[action]], dtype=mx.int32)
        valid = metadata[..., 7] > 0
        left = int(mx.argmax(model.left_logits(states, registers, actions, valid)[0, 0]).item())
        if action < 2:
            left_mx = mx.array([[left]], dtype=mx.int32)
            right = int(mx.argmax(model.right_logits(states, registers, actions, left_mx, valid)[0, 0]).item())
    mx.eval(states)
    return (action, left, right), states[:, -1, :]
