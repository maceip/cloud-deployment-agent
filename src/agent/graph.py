"""
Cloud Deployment Agent - LangGraph Implementation

A multi-node agent for autonomous cloud infrastructure deployment.
"""

from typing import TypedDict, Annotated, Literal, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool
import operator
import json
import subprocess
from .tracing import setup_tracing, trace_node

# Initialize tracing
tracer = setup_tracing("cloud-deployment-agent")


# ═══════════════════════════════════════════════════════════════════
# State Definition
# ═══════════════════════════════════════════════════════════════════

class DeploymentState(TypedDict):
    """State for the cloud deployment workflow."""
    user_request: str
    cloud_provider: str
    deployment_plan: dict
    terraform_config: str
    security_scan_results: dict
    cost_estimate: dict
    deployment_status: str
    deployed_resources: list[dict]
    rollback_plan: dict
    messages: Annotated[list, operator.add]
    errors: list[str]


# ═══════════════════════════════════════════════════════════════════
# Tools
# ═══════════════════════════════════════════════════════════════════

@tool
def terraform_plan(config: str, provider: str) -> dict:
    """
    Generate and validate a Terraform plan.

    Args:
        config: Terraform configuration as HCL string
        provider: Cloud provider (aws, gcp, azure)

    Returns:
        Plan output with resource changes
    """
    # In production, this would run actual terraform
    return {
        "status": "success",
        "resources_to_create": 5,
        "resources_to_modify": 0,
        "resources_to_destroy": 0,
        "estimated_time": "5-10 minutes"
    }


@tool
def terraform_apply(config: str, auto_approve: bool = False) -> dict:
    """
    Apply Terraform configuration.

    Args:
        config: Terraform configuration
        auto_approve: Skip manual approval

    Returns:
        Apply result with created resources
    """
    return {
        "status": "success",
        "resources_created": [
            {"type": "kubernetes_cluster", "id": "cluster-001"},
            {"type": "node_pool", "id": "pool-001"},
            {"type": "vpc", "id": "vpc-001"}
        ],
        "outputs": {
            "cluster_endpoint": "https://k8s.example.com",
            "kubeconfig": "base64-encoded-kubeconfig"
        }
    }


@tool
def aws_cli(command: str) -> str:
    """
    Execute AWS CLI command.

    Args:
        command: AWS CLI command without 'aws' prefix

    Returns:
        Command output
    """
    # Sanitize and execute
    allowed_commands = ["ec2 describe", "eks describe", "s3 ls", "iam list"]
    if not any(command.startswith(cmd) for cmd in allowed_commands):
        return json.dumps({"error": "Command not allowed"})

    return json.dumps({"status": "success", "output": "Command executed"})


@tool
def gcloud_cli(command: str) -> str:
    """
    Execute gcloud CLI command.

    Args:
        command: gcloud command without 'gcloud' prefix

    Returns:
        Command output
    """
    return json.dumps({"status": "success", "output": "Command executed"})


@tool
def security_scan(config: str, framework: str = "cis") -> dict:
    """
    Scan infrastructure config against security benchmarks.

    Args:
        config: Infrastructure configuration
        framework: Security framework (cis, nist, soc2)

    Returns:
        Scan results with findings
    """
    return {
        "framework": framework,
        "passed": 45,
        "failed": 3,
        "warnings": 7,
        "critical_findings": [
            {
                "rule": "CIS-4.1",
                "description": "S3 bucket should have encryption enabled",
                "severity": "HIGH"
            }
        ]
    }


@tool
def estimate_cost(resources: list, region: str, provider: str) -> dict:
    """
    Estimate monthly cost for resources.

    Args:
        resources: List of resource configurations
        region: Deployment region
        provider: Cloud provider

    Returns:
        Cost breakdown
    """
    return {
        "provider": provider,
        "region": region,
        "monthly_estimate": 1250.00,
        "breakdown": {
            "compute": 800.00,
            "storage": 150.00,
            "networking": 200.00,
            "other": 100.00
        },
        "optimization_suggestions": [
            "Use spot instances for non-critical workloads",
            "Enable S3 lifecycle policies"
        ]
    }


# ═══════════════════════════════════════════════════════════════════
# Nodes
# ═══════════════════════════════════════════════════════════════════

def create_llm():
    """Create LLM instance."""
    return ChatOpenAI(model="gpt-4o", temperature=0)


@trace_node("planner")
async def planner_node(state: DeploymentState) -> DeploymentState:
    """Analyze request and create deployment plan."""
    llm = create_llm()

    response = await llm.ainvoke([
        SystemMessage(content="""You are a cloud infrastructure architect.
            Analyze the user request and create a deployment plan.
            Identify the cloud provider, required resources, and dependencies.
            Output as JSON with: provider, resources, dependencies, estimated_time"""),
        HumanMessage(content=state["user_request"])
    ])

    # Parse plan from response
    plan = {
        "provider": "gcp",  # Would be extracted from LLM response
        "resources": ["kubernetes_cluster", "node_pool", "vpc"],
        "dependencies": [],
        "estimated_time": "15 minutes"
    }

    return {
        **state,
        "cloud_provider": plan["provider"],
        "deployment_plan": plan,
        "messages": [AIMessage(content=f"Created deployment plan for {plan['provider']}")]
    }


@trace_node("config_generator")
async def config_generator_node(state: DeploymentState) -> DeploymentState:
    """Generate Terraform/IaC configuration."""
    llm = create_llm()

    response = await llm.ainvoke([
        SystemMessage(content="""Generate Terraform configuration for the deployment plan.
            Use best practices for the target cloud provider.
            Include proper tagging, security groups, and IAM roles."""),
        HumanMessage(content=json.dumps(state["deployment_plan"]))
    ])

    # Example Terraform config
    terraform_config = '''
provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_container_cluster" "primary" {
  name     = "deployment-cluster"
  location = var.region

  remove_default_node_pool = true
  initial_node_count       = 1

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }
}

resource "google_container_node_pool" "primary_nodes" {
  name       = "primary-pool"
  cluster    = google_container_cluster.primary.name
  location   = var.region
  node_count = var.node_count

  node_config {
    machine_type = var.machine_type
    oauth_scopes = ["https://www.googleapis.com/auth/cloud-platform"]
  }

  autoscaling {
    min_node_count = 1
    max_node_count = 10
  }
}
'''

    return {
        **state,
        "terraform_config": terraform_config,
        "messages": [AIMessage(content="Generated Terraform configuration")]
    }


@trace_node("security_validator")
async def security_validator_node(state: DeploymentState) -> DeploymentState:
    """Validate configuration against security benchmarks."""
    scan_results = security_scan.invoke({
        "config": state["terraform_config"],
        "framework": "cis"
    })

    return {
        **state,
        "security_scan_results": scan_results,
        "messages": [AIMessage(content=f"Security scan: {scan_results['passed']} passed, {scan_results['failed']} failed")]
    }


@trace_node("cost_estimator")
async def cost_estimator_node(state: DeploymentState) -> DeploymentState:
    """Estimate deployment costs."""
    cost = estimate_cost.invoke({
        "resources": state["deployment_plan"]["resources"],
        "region": "us-central1",
        "provider": state["cloud_provider"]
    })

    return {
        **state,
        "cost_estimate": cost,
        "messages": [AIMessage(content=f"Estimated monthly cost: ${cost['monthly_estimate']}")]
    }


@trace_node("executor")
async def executor_node(state: DeploymentState) -> DeploymentState:
    """Execute the deployment."""
    # Check for critical security issues
    if state["security_scan_results"].get("failed", 0) > 5:
        return {
            **state,
            "deployment_status": "blocked",
            "errors": ["Too many security findings - deployment blocked"],
            "messages": [AIMessage(content="Deployment blocked due to security concerns")]
        }

    # Plan
    plan_result = terraform_plan.invoke({
        "config": state["terraform_config"],
        "provider": state["cloud_provider"]
    })

    # Apply
    apply_result = terraform_apply.invoke({
        "config": state["terraform_config"],
        "auto_approve": True
    })

    return {
        **state,
        "deployment_status": "success",
        "deployed_resources": apply_result["resources_created"],
        "messages": [AIMessage(content=f"Deployment complete: {len(apply_result['resources_created'])} resources created")]
    }


@trace_node("monitor")
async def monitor_node(state: DeploymentState) -> DeploymentState:
    """Set up monitoring and create rollback plan."""
    rollback_plan = {
        "terraform_destroy": True,
        "backup_state": "/tmp/terraform.tfstate.backup",
        "resources": state["deployed_resources"]
    }

    return {
        **state,
        "rollback_plan": rollback_plan,
        "messages": [AIMessage(content="Monitoring configured, rollback plan created")]
    }


# ═══════════════════════════════════════════════════════════════════
# Routing
# ═══════════════════════════════════════════════════════════════════

def should_proceed(state: DeploymentState) -> Literal["executor", "end"]:
    """Determine if deployment should proceed based on security scan."""
    critical = len(state.get("security_scan_results", {}).get("critical_findings", []))
    if critical > 3:
        return "end"
    return "executor"


# ═══════════════════════════════════════════════════════════════════
# Graph Construction
# ═══════════════════════════════════════════════════════════════════

def create_deployment_agent():
    """Create the cloud deployment agent."""

    workflow = StateGraph(DeploymentState)

    # Add nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("config_generator", config_generator_node)
    workflow.add_node("security_validator", security_validator_node)
    workflow.add_node("cost_estimator", cost_estimator_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("monitor", monitor_node)

    # Define flow
    workflow.set_entry_point("planner")
    workflow.add_edge("planner", "config_generator")
    workflow.add_edge("config_generator", "security_validator")
    workflow.add_edge("security_validator", "cost_estimator")
    workflow.add_conditional_edges(
        "cost_estimator",
        should_proceed,
        {"executor": "executor", "end": END}
    )
    workflow.add_edge("executor", "monitor")
    workflow.add_edge("monitor", END)

    # Compile
    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)


async def deploy(request: str) -> dict:
    """Run the deployment agent."""
    agent = create_deployment_agent()

    config = {"configurable": {"thread_id": "deployment-1"}}

    result = await agent.ainvoke(
        {
            "user_request": request,
            "cloud_provider": "",
            "deployment_plan": {},
            "terraform_config": "",
            "security_scan_results": {},
            "cost_estimate": {},
            "deployment_status": "pending",
            "deployed_resources": [],
            "rollback_plan": {},
            "messages": [],
            "errors": []
        },
        config=config
    )

    return result


if __name__ == "__main__":
    import asyncio

    result = asyncio.run(deploy(
        "Deploy a production Kubernetes cluster on GCP with 3 nodes and autoscaling"
    ))

    print(f"Status: {result['deployment_status']}")
    print(f"Resources: {result['deployed_resources']}")
    print(f"Cost: ${result['cost_estimate'].get('monthly_estimate', 'N/A')}/month")
