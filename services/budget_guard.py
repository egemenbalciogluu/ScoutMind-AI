import math


class BudgetGuard:

    def __init__(self, budget):

        if budget is not None:
            if (
                not math.isfinite(budget)
                or budget <= 0
            ):
                raise ValueError(
                    "Budget must be positive and finite."
                )

        self.__budget = budget

    @property
    def budget(self):
        return self.__budget

    def is_affordable(self, market_value):

        if market_value is None:
            return False

        if not math.isfinite(market_value):
            return False

        if market_value <= 0:
            return False

        if self.__budget is None:
            return None

        return market_value <= self.__budget

    def remaining_budget(self, market_value):

        if self.is_affordable(market_value) is not True:
            return None

        return self.__budget - market_value
