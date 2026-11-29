"""Exclude padding while delegating the pinned MLX-LM loss and training APIs."""
from functools import partial
import hashlib
import inspect

import mlx.core as mx
from mlx_lm.tuner.trainer import default_loss as stock_loss

STOCK_LOSS_SHA256='57a73ea5a993ca52fe02282aed1cf8643b0e91ca1c66a1afc54de4ce639dda8c'


def validate():
    digest=hashlib.sha256(inspect.getsource(stock_loss).encode()).hexdigest()
    if digest!=STOCK_LOSS_SHA256:
        raise ValueError('Review assistant-mask compatibility with the installed MLX-LM loss before training')
    return {'stock_loss_sha256':digest,'policy':'Target positions offset <= index < sequence_length; exclude padding.'}


def loss(model,batch,lengths):
    # The pinned upstream function tests index <= its second bound. Supply the
    # last real token index rather than the number of tokens. Logits, CE and
    # reduction remain the upstream implementation; no implementation is copied.
    last_indices=mx.stack([lengths[:,0],lengths[:,1]-1],axis=1)
    return stock_loss(model,batch,last_indices)


def main():
    validate()
    from mlx_lm import lora
    lora.train=partial(lora.train,loss=loss)
    lora.evaluate=partial(lora.evaluate,loss=loss)
    lora.main()


if __name__=='__main__':main()
