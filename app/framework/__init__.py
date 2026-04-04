"""
Async Processing Framework - Base classes and abstractions for pluggable processors.
"""

from app.framework.base import (
    PipelineProcessor,
    ProcessingPipeline,
    ProcessorConfig,
    ProcessingContext,
)

__all__ = [
    "PipelineProcessor",
    "ProcessingPipeline",
    "ProcessorConfig",
    "ProcessingContext",
]
