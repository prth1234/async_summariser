"""
Base abstractions for the async processing framework.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

T = TypeVar("T")
ResultType = TypeVar("ResultType")


@dataclass
class ProcessorConfig:
    """Configuration for a processor."""

    name: str
    enabled: bool = True
    timeout_seconds: int = 60
    retry_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ProcessingContext:
    """Context passed through the pipeline."""

    input_data: Any
    metadata: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    results: dict[str, Any] = field(default_factory=dict)

    def add_error(self, error: str) -> None:
        """Add an error to the context."""
        self.errors.append(error)

    def set_result(self, key: str, value: Any) -> None:
        """Set a result in the context."""
        self.results[key] = value

    def get_result(self, key: str) -> Any:
        """Get a result from the context."""
        return self.results.get(key)


class PipelineProcessor(ABC, Generic[T, ResultType]):
    """Abstract base class for all pipeline processors."""

    def __init__(self, config: ProcessorConfig):
        self.config = config

    @abstractmethod
    async def process(self, context: ProcessingContext) -> ResultType:
        """
        Process the input data.

        Args:
            context: The processing context

        Returns:
            The processed result
        """
        pass

    async def validate(self, context: ProcessingContext) -> bool:
        """
        Validate the input data before processing.

        Args:
            context: The processing context

        Returns:
            True if valid, False otherwise
        """
        return True

    async def on_success(self, context: ProcessingContext, result: ResultType) -> None:
        """Called after successful processing."""
        pass

    async def on_error(self, context: ProcessingContext, error: Exception) -> None:
        """Called after an error during processing."""
        pass


class ProcessingPipeline:
    """Pipeline for chaining multiple processors."""

    def __init__(self, pipeline_id: str):
        self.pipeline_id = pipeline_id
        self.processors: list[PipelineProcessor] = []

    def add_processor(self, processor: PipelineProcessor) -> ProcessingPipeline:
        """Add a processor to the pipeline."""
        self.processors.append(processor)
        return self

    async def execute(self, input_data: Any, metadata: dict[str, Any] | None = None) -> ProcessingContext:
        """
        Execute the pipeline.

        Args:
            input_data: The input data to process
            metadata: Optional metadata to pass through the pipeline

        Returns:
            The processing context with all results
        """
        context = ProcessingContext(
            input_data=input_data,
            metadata=metadata or {},
        )

        for processor in self.processors:
            if not processor.config.enabled:
                continue

            try:
                if not await processor.validate(context):
                    context.add_error(f"Validation failed in {processor.config.name}")
                    continue

                result = await processor.process(context)
                context.set_result(processor.config.name, result)
                await processor.on_success(context, result)

            except Exception as exc:
                context.add_error(f"{processor.config.name}: {str(exc)}")
                await processor.on_error(context, exc)

        return context
