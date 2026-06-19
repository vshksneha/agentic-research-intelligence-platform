"""
Multi-Agent Architecture - Base Agent Class and Agent Orchestration
"""

from typing import Any, Dict, List, Optional
from abc import ABC, abstractmethod
from datetime import datetime
from src.core import (
    AgentType,
    AgentStatus,
    ExecutionPhase,
    AgentTrace,
    ResearchPlan,
    ResearchFindings,
    CritiqueResult,
    ResearchReport,
    get_settings,
)
from src.observability.logging import get_logger, get_tracer, ExecutionTracer
from src.reliability import retry_with_backoff

logger = get_logger(__name__)


class BaseAgent(ABC):
    """
    Base class for all agents in the multi-agent system.
    Provides common functionality for logging, tracing, and state management.
    """

    def __init__(self, agent_type: AgentType):
        self.agent_type = agent_type
        self.status = AgentStatus.IDLE
        self.tracer = get_tracer(agent_type.value)
        self.logger = get_logger(f"{__name__}.{agent_type.value}")
        self.execution_id: Optional[str] = None
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.settings = get_settings()

    def set_execution_context(self, execution_id: str) -> None:
        """Set the execution context for this agent."""
        self.execution_id = execution_id
        self.logger.info(f"Execution context set: {execution_id}")

    @abstractmethod
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute agent logic. Must be implemented by subclasses.

        Args:
            input_data: Input data for the agent

        Returns:
            Output data from the agent
        """
        raise NotImplementedError

    def _start_execution(self) -> None:
        """Mark the start of agent execution."""
        self.status = AgentStatus.RUNNING
        self.start_time = datetime.utcnow()
        self.logger.info(f"Agent execution started: {self.agent_type.value}")

    def _end_execution(self, success: bool = True) -> None:
        """Mark the end of agent execution."""
        self.end_time = datetime.utcnow()
        self.status = AgentStatus.COMPLETED if success else AgentStatus.FAILED

        duration = (self.end_time -
                    self.start_time).total_seconds() if self.start_time else 0
        self.logger.info(
            f"Agent execution finished: {self.agent_type.value}",
            duration_seconds=duration,
            status=self.status.value,
        )

    def create_trace(
        self,
        input_prompt: str,
        output: Optional[str] = None,
        tools_used: Optional[List[str]] = None,
        error: Optional[str] = None,
    ) -> AgentTrace:
        """
        Create an execution trace for observability.

        Args:
            input_prompt: Input prompt/instructions
            output: Agent output
            tools_used: List of tools used
            error: Error message if execution failed

        Returns:
            AgentTrace instance
        """
        return AgentTrace(
            agent_type=self.agent_type,
            execution_id=self.execution_id or "unknown",
            start_time=self.start_time or datetime.utcnow(),
            end_time=self.end_time,
            status=self.status,
            input_prompt=input_prompt[:500],  # Truncate for logging
            output=output[:500] if output else None,
            tools_used=tools_used or [],
            error=error,
        )


class PlannerAgent(BaseAgent):
    """
    Planner Agent: Creates research plans and strategies.
    - Analyzes research topics
    - Generates search queries
    - Creates execution plans
    """

    def __init__(self):
        super().__init__(AgentType.PLANNER)

    @retry_with_backoff(max_attempts=3, initial_delay=2.0)
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute planning logic.

        Args:
            input_data: Contains 'topic', 'domain', 'num_papers', etc.

        Returns:
            Output with research plan
        """
        try:
            self._start_execution()

            topic = input_data.get("topic", "")
            domain = input_data.get("domain", "computer_science")
            num_papers = input_data.get("num_papers", 10)

            self.logger.info(f"Planning research for topic: {topic}")

            # Generate search queries (simplified for demo)
            search_queries = self._generate_search_queries(topic)

            # Create research plan
            plan = ResearchPlan(
                research_topic=topic,
                domain=domain,
                research_questions=self._generate_research_questions(topic),
                key_concepts=self._extract_key_concepts(topic),
                search_queries=search_queries,
                expected_output_format="LaTeX research paper",
                num_papers_to_retrieve=num_papers,
            )

            output = {
                "status": "success",
                "plan": plan,
                "search_queries": search_queries,
            }

            self._end_execution(success=True)
            return output

        except Exception as e:
            self.logger.error(f"Planning failed", exception=e)
            self._end_execution(success=False)
            return {"status": "error", "error": str(e)}

    def _generate_search_queries(self, topic: str) -> List[str]:
        """Generate search queries for the topic."""
        # Simplified query generation
        queries = [
            topic,
            f"{topic} recent developments",
            f"{topic} survey",
            f"{topic} applications",
            f"{topic} challenges",
        ]
        return queries[:3]

    def _generate_research_questions(self, topic: str) -> List[str]:
        """Generate research questions."""
        return [
            f"What are the current state-of-the-art approaches in {topic}?",
            f"What are the key challenges in {topic}?",
            f"What are promising future research directions in {topic}?",
        ]

    def _extract_key_concepts(self, topic: str) -> List[str]:
        """Extract key concepts from topic."""
        # Simplified concept extraction
        return topic.split() + ["research", "analysis", "methodology"]


class RetrieverAgent(BaseAgent):
    """
    Retriever Agent: Retrieves relevant documents and context.
    - Performs arXiv searches
    - Retrieves contextual information from vector store
    - Manages document collection
    """

    def __init__(self):
        super().__init__(AgentType.RETRIEVER)

    @retry_with_backoff(max_attempts=3, initial_delay=2.0)
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute retrieval logic.

        Args:
            input_data: Contains 'search_queries', 'query', etc.

        Returns:
            Output with retrieved documents
        """
        try:
            self._start_execution()

            search_queries = input_data.get("search_queries", [])
            query = input_data.get("query", "")

            self.logger.info(
                f"Retrieving documents for {len(search_queries)} queries")

            retrieved_docs = {
                "papers": [],
                "context": [],
                "num_papers": 0,
            }

            # This will be integrated with actual arXiv API and vector store
            # For now, return placeholder
            self._end_execution(success=True)
            return retrieved_docs

        except Exception as e:
            self.logger.error(f"Retrieval failed", exception=e)
            self._end_execution(success=False)
            return {"status": "error", "error": str(e)}


class ResearcherAgent(BaseAgent):
    """
    Researcher Agent: Analyzes papers and generates insights.
    - Reads and understands papers
    - Identifies key findings
    - Analyzes research gaps
    """

    def __init__(self):
        super().__init__(AgentType.RESEARCHER)

    @retry_with_backoff(max_attempts=3, initial_delay=2.0)
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute research analysis.

        Args:
            input_data: Contains 'papers', 'context', etc.

        Returns:
            Output with research findings
        """
        try:
            self._start_execution()

            papers = input_data.get("papers", [])
            self.logger.info(f"Analyzing {len(papers)} papers")

            findings = ResearchFindings(
                key_findings=[],
                supporting_evidence=[],
                research_gaps=[],
                potential_future_work=[],
                source_papers=[],
            )

            self._end_execution(success=True)
            return {
                "status": "success",
                "findings": findings,
            }

        except Exception as e:
            self.logger.error(f"Research analysis failed", exception=e)
            self._end_execution(success=False)
            return {"status": "error", "error": str(e)}


class CriticAgent(BaseAgent):
    """
    Critic Agent: Reviews and critiques research outputs.
    - Evaluates faithfulness and relevance
    - Detects hallucinations
    - Checks source attribution
    - Provides improvement suggestions
    """

    def __init__(self):
        super().__init__(AgentType.CRITIC)

    @retry_with_backoff(max_attempts=3, initial_delay=2.0)
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute critique logic.

        Args:
            input_data: Contains 'findings', 'report', etc.

        Returns:
            Output with critique results
        """
        try:
            self._start_execution()

            findings = input_data.get("findings")
            report = input_data.get("report")

            self.logger.info("Evaluating research quality")

            critique = CritiqueResult(
                faithfulness_score=0.85,
                completeness_score=0.80,
                relevance_score=0.90,
                hallucination_detected=False,
                issues=[],
                recommendations=[],
                approved_for_publication=True,
            )

            self._end_execution(success=True)
            return {
                "status": "success",
                "critique": critique,
            }

        except Exception as e:
            self.logger.error(f"Critique failed", exception=e)
            self._end_execution(success=False)
            return {"status": "error", "error": str(e)}


class ReportGeneratorAgent(BaseAgent):
    """
    Report Generator Agent: Creates final research report.
    - Synthesizes findings into report
    - Generates LaTeX formatted output
    - Creates visualizations and summaries
    """

    def __init__(self):
        super().__init__(AgentType.REPORT_GENERATOR)

    @retry_with_backoff(max_attempts=3, initial_delay=2.0)
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute report generation.

        Args:
            input_data: Contains 'findings', 'plan', etc.

        Returns:
            Output with generated report
        """
        try:
            self._start_execution()

            findings = input_data.get("findings")
            plan = input_data.get("plan")

            self.logger.info("Generating research report")

            report = ResearchReport(
                title=f"Research Report: {plan.research_topic if plan else 'Study'}",
                abstract="Abstract will be generated here",
                content="Report content will be generated here",
                references=[],
                metadata={},
            )

            self._end_execution(success=True)
            return {
                "status": "success",
                "report": report,
            }

        except Exception as e:
            self.logger.error(f"Report generation failed", exception=e)
            self._end_execution(success=False)
            return {"status": "error", "error": str(e)}
