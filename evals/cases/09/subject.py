class Stock:
    def __init__(self):
        self.latest = {}

    def apply(self, sku, sequence, quantity):
        if sequence > self.latest.get(sku, (-1, None))[0]:
            self.latest[sku] = (sequence, quantity)

    def read(self, sku):
        return self.latest.get(sku, (-1, None))[1]
