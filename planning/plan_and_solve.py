from dataclasses import dataclass, field
from typing import Callable, Any, Dict, List


@dataclass
class PlanStep:
    """Represents a single deterministic step in a Plan-and-Solve sequence."""
    step_num: int
    title: str
    description: str
    executor: Callable[[Dict[str, Any]], Dict[str, Any]]


class PlanAndSolveEngine:
    """
    Plan-and-Solve (PS) Engine.
    Designed for linear, deterministic, single-pass sub-tasks.
    Separates explicit upfront plan generation from sequential step execution.
    """
    def __init__(self, task_name: str):
        self.task_name = task_name
        self.plan: List[PlanStep] = []

    def add_step(self, title: str, description: str, executor: Callable[[Dict[str, Any]], Dict[str, Any]]):
        """Appends an explicit step to the linear plan."""
        step_num = len(self.plan) + 1
        self.plan.append(PlanStep(
            step_num=step_num,
            title=title,
            description=description,
            executor=executor
        ))

    def display_plan(self):
        """Prints the upfront plan before execution."""
        print("=" * 70)
        print(f"📋 PLAN-AND-SOLVE: PLAN GENERATED FOR [{self.task_name}]")
        print("=" * 70)
        for step in self.plan:
            print(f"  Step {step.step_num}: {step.title}")
            print(f"         └─ {step.description}")
        print("=" * 70)

    def execute(self, initial_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes the plan step-by-step in a single deterministic pass,
        accumulating intermediate mathematical and logical context.
        """
        self.display_plan()
        context = initial_context.copy()

        print("\n🚀 EXECUTING PLAN STEP-BY-STEP (Single Pass)")
        print("-" * 70)

        for step in self.plan:
            print(f"\n[Step {step.step_num}/{len(self.plan)}] {step.title}")
            print(f"   Executing: {step.description}")
            
            # Execute step executor with accumulated context
            step_output = step.executor(context)
            
            # Merge step result into shared execution context
            context.update(step_output)
            
            # Log intermediate context variables produced by this step
            for key, val in step_output.items():
                if isinstance(val, float):
                    print(f"   └── Calculated {key}: ${val:,.2f}")
                else:
                    print(f"   └── Result {key}: {val}")

        print("\n" + "=" * 70)
        print("✅ PLAN-AND-SOLVE EXECUTION COMPLETE")
        print("=" * 70)
        return context


# =====================================================================
# REAL-WORLD TEST CASE: Commercial Multi-Tier Settlement Calculation
# =====================================================================

def step1_tier1_base_usage(ctx: Dict[str, Any]) -> Dict[str, Any]:
    tier1_kwh = ctx["tier1_kwh"]
    tier1_rate = ctx["tier1_rate"]
    cost = tier1_kwh * tier1_rate
    return {"tier1_cost": cost}


def step2_tier2_surge_usage(ctx: Dict[str, Any]) -> Dict[str, Any]:
    tier2_kwh = ctx["tier2_kwh"]
    tier2_rate = ctx["tier2_rate"]
    surge_cost = tier2_kwh * tier2_rate
    total_energy_subtotal = ctx["tier1_cost"] + surge_cost
    return {
        "tier2_cost": surge_cost,
        "energy_subtotal": total_energy_subtotal
    }


def step3_apply_municipal_tax(ctx: Dict[str, Any]) -> Dict[str, Any]:
    subtotal = ctx["energy_subtotal"]
    tax_rate = ctx["tax_rate"]
    tax_amount = subtotal * tax_rate
    total_with_tax = subtotal + tax_amount
    return {
        "tax_amount": tax_amount,
        "gross_bill_amount": total_with_tax
    }


def step4_deduct_deposit_and_interest(ctx: Dict[str, Any]) -> Dict[str, Any]:
    gross_bill = ctx["gross_bill_amount"]
    deposit = ctx["deposit_principal"]
    interest = ctx["deposit_interest"]
    
    total_credit = deposit + interest
    net_settlement = gross_bill - total_credit
    
    return {
        "total_deposit_credit": total_credit,
        "net_final_settlement_balance": net_settlement,
        "settlement_status": "CREDIT_REFUND_DUE" if net_settlement < 0 else "PAYMENT_REQUIRED"
    }


# =====================================================================
# RUNNING THE TEST
# =====================================================================
if __name__ == "__main__":
    ps_engine = PlanAndSolveEngine(task_name="Commercial Multi-Tier Settlement")

    # Upfront Plan Formulation
    ps_engine.add_step(
        title="Calculate Tier-1 Base Energy Cost",
        description="Multiply Tier-1 kWh consumption by standard base rate ($0.10/kWh).",
        executor=step1_tier1_base_usage
    )

    ps_engine.add_step(
        title="Calculate Tier-2 Surge Energy Cost",
        description="Multiply Tier-2 peak kWh consumption by surge rate ($0.18/kWh) and compute energy subtotal.",
        executor=step2_tier2_surge_usage
    )

    ps_engine.add_step(
        title="Apply Municipal Utility Tax",
        description="Calculate 5.0% municipal utility tax on energy subtotal to derive gross balance.",
        executor=step3_apply_municipal_tax
    )

    ps_engine.add_step(
        title="Deduct Security Deposit & Accrued Interest",
        description="Subtract initial deposit principal ($1,000) and accrued interest ($50) to produce final net settlement.",
        executor=step4_deduct_deposit_and_interest
    )

    # Initial Input Context for Commercial Account COMM-7701
    account_context = {
        "account_id": "COMM-7701",
        "tier1_kwh": 10000,      # 10,000 kWh @ $0.10 = $1,000.00
        "tier1_rate": 0.10,
        "tier2_kwh": 4000,       # 4,000 kWh @ $0.18  = $720.00
        "tier2_rate": 0.18,      # Energy Subtotal    = $1,720.00
        "tax_rate": 0.05,        # 5% Tax             = $86.00 (Gross = $1,806.00)
        "deposit_principal": 1000.0, # Deposit Credit = $1,050.00
        "deposit_interest": 50.0     # Net Settlement = $756.00
    }

    # Execute Plan-and-Solve
    final_settlement = ps_engine.execute(account_context)