KINDS = ('TRANSFER','CASH_OUT','PAYMENT','CASH_IN','DEBIT')

def sample(rng):
    account=f"C{rng.randrange(1000,2000)}"
    fraud=rng.random()<.025
    if fraud:
        kind=rng.choice(['TRANSFER','TRANSFER','CASH_OUT','PAYMENT'])
        amount=rng.lognormvariate(11.15,1.0)
    else:
        kind=rng.choices(KINDS,[30,30,34,4,2])[0]
        amount=rng.uniform(50000,150000) if rng.random()<.085 else rng.uniform(10,9000)
    return account,kind,round(amount*100),int(fraud)
