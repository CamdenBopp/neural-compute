"""Fit small task-specific latent programs through frozen neural operators.

This performs optimization at task time; it is not a trained feed-forward
planner. It requires numerical demonstrations and a caller-supplied chain length.
"""

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from composer import execute_candidates
from routing import validate_demonstrations


class LatentPrograms(nn.Module):
    def __init__(self, tasks, restarts, length):
        super().__init__()
        self.logits = 0.5 * mx.random.normal((tasks, restarts, length, 3))


def fit_programs(executor, demonstrations, length, *, seed=42, steps=400, restarts=8):
    demonstrations = validate_demonstrations(demonstrations)
    if not isinstance(length, (int, np.integer)) or not 1 <= length <= 3:
        raise ValueError('Provide an integer chain length in [1,3]')
    if steps < 1 or restarts < 1:
        raise ValueError('Optimization steps and restarts must be positive')
    mx.random.seed(seed)
    model = LatentPrograms(len(demonstrations), restarts, length)
    mx.eval(model.parameters())
    initial_tokens = np.argmax(np.array(model.logits), axis=-1)
    optimizer = optim.Adam(learning_rate=0.05)
    coordinates = mx.array(demonstrations[..., :2])
    targets = mx.array(demonstrations[..., 2])[:, None, :]

    def loss_fn(model, temperature):
        value = mx.broadcast_to(coordinates[:, None, :, 0], (len(demonstrations), restarts, demonstrations.shape[1]))
        second = mx.broadcast_to(coordinates[:, None, :, 1], value.shape)
        gates = mx.softmax(model.logits / temperature, axis=-1)
        for step in range(length):
            candidates = executor.candidates(value, second)
            value = mx.clip(mx.sum(candidates * gates[:, :, step, None, :], axis=-1), -1, 1)
        residual = mx.mean((value - targets) ** 2)
        entropy = -mx.mean(mx.sum(gates * mx.log(mx.maximum(gates, 1e-8)), axis=-1))
        return residual + 0.0001 * entropy

    # Only the task logits are parameters of model. Expert weights are external,
    # fixed arrays captured by the loss; gradients update no expert parameters.
    loss_and_grad = nn.value_and_grad(model, loss_fn)
    for step in range(steps):
        temperature = max(0.15, 1 - step / steps)
        loss, grads = loss_and_grad(model, temperature)
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
    final_tokens = np.argmax(np.array(model.logits), axis=-1)
    selected, random_control, support_errors, initial_errors = [], [], [], []
    for task, demonstration in enumerate(demonstrations):
        # Evaluate hard programs after optimization; soft mixtures cannot pass
        # as a discrete compositional solution merely by fitting the examples.
        def choose(tokens):
            predictions = execute_candidates(executor, tokens, demonstration[:, :2])
            residual = np.mean((predictions - demonstration[:, 2]) ** 2, axis=-1)
            best = int(np.argmin(residual))
            return tuple(int(t) for t in tokens[best]), float(np.sqrt(residual[best]))

        program, error = choose(final_tokens[task])
        initial, initial_error = choose(initial_tokens[task])
        selected.append(program)
        random_control.append(initial)
        support_errors.append(error)
        initial_errors.append(initial_error)
    return {
        'programs': selected, 'random_control_programs': random_control,
        'support_rmse': support_errors, 'random_control_support_rmse': initial_errors,
        'logits': np.array(model.logits),
    }
