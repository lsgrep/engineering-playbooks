class Directory:
    def __init__(self, fetch):
        self.fetch = fetch
        self.names = {}

    async def department(self, employee):
        if employee not in self.names:
            name = await self.fetch(employee)
            self.names[employee] = name
        return self.names[employee]

    def changed(self, employee):
        self.names.pop(employee, None)
