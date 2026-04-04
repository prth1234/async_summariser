"""
Examples and recipes for using the async processing framework and use cases.

Run with: python -m examples.getting_started
"""

import asyncio
from app.redis_client import create_redis_pool
from app.use_cases import (
    SummarizationUseCase,
    TranslationUseCase,
    ExtractionUseCase,
    ClassificationUseCase,
)


# ============================================================================
# EXAMPLE 1: Basic Summarization
# ============================================================================

async def example_summarization():
    """Summarize content from a URL."""
    print("\n" + "="*70)
    print("EXAMPLE 1: Summarization")
    print("="*70)
    
    redis = create_redis_pool()
    use_case = SummarizationUseCase(redis)
    
    result = await use_case.execute(
        text="Apple Inc. is an American technology company that designs and manufactures "
             "consumer electronics, computer software, and online services. The company's hardware "
             "products include the iPhone smartphone, iPad tablet computer, and Mac personal computer. "
             "Its software includes the macOS and iOS operating systems and the iCloud cloud service. "
             "Apple also operates the iTunes Store, the App Store, and Apple Music streaming service. "
             "Founded in 1976 by Steve Jobs, Steve Wozniak, and Ronald Wayne, Apple is now one of the "
             "world's most valuable companies.",
        use_cache=True
    )
    
    print(f"Summary: {result['summary']}")
    print(f"Cached: {result['cached']}")
    print(f"Content Hash: {result['content_hash'][:16]}...")
    
    # Second call should be cached
    print("\nCalling again (should be cached)...")
    result2 = await use_case.execute(
        text="Apple Inc. is an American technology company that designs and manufactures "
             "consumer electronics, computer software, and online services. The company's hardware "
             "products include the iPhone smartphone, iPad tablet computer, and Mac personal computer. "
             "Its software includes the macOS and iOS operating systems and the iCloud cloud service. "
             "Apple also operates the iTunes Store, the App Store, and Apple Music streaming service. "
             "Founded in 1976 by Steve Jobs, Steve Wozniak, and Ronald Wayne, Apple is now one of the "
             "world's most valuable companies.",
        use_cache=True
    )
    print(f"Cached: {result2['cached']}")
    
    await redis.close()


# ============================================================================
# EXAMPLE 2: Translation
# ============================================================================

async def example_translation():
    """Translate content to different languages."""
    print("\n" + "="*70)
    print("EXAMPLE 2: Translation")
    print("="*70)
    
    redis = create_redis_pool()
    use_case = TranslationUseCase(redis)
    
    original_text = (
        "The quick brown fox jumps over the lazy dog. "
        "This is a common English pangram used to test character sets."
    )
    
    for language in ["Spanish", "French", "German"]:
        print(f"\nTranslating to {language}...")
        result = await use_case.execute(
            text=original_text,
            target_language=language,
            use_cache=True
        )
        print(f"{language} Translation: {result['translation'][:100]}...")
    
    await redis.close()


# ============================================================================
# EXAMPLE 3: Information Extraction
# ============================================================================

async def example_extraction():
    """Extract entities, dates, and contacts from content."""
    print("\n" + "="*70)
    print("EXAMPLE 3: Information Extraction")
    print("="*70)
    
    redis = create_redis_pool()
    use_case = ExtractionUseCase(redis)
    
    text = """
    John Smith is the CEO of TechCorp Inc., founded in 2015 in Silicon Valley, California.
    The company operates from San Francisco and has offices in New York and London.
    Contact: john.smith@techcorp.com or +1-650-555-0123.
    They released Version 3.0 on March 15, 2026.
    Partnership with Google announced on Q3 2025.
    """
    
    print("Extracting named entities...")
    entities = await use_case.execute(
        text=text,
        extraction_type="entities",
        use_cache=False
    )
    print(f"Entities:\n{entities['extracted_data']}\n")
    
    print("Extracting dates and time references...")
    dates = await use_case.execute(
        text=text,
        extraction_type="dates",
        use_cache=False
    )
    print(f"Dates:\n{dates['extracted_data']}\n")
    
    print("Extracting contact information...")
    contacts = await use_case.execute(
        text=text,
        extraction_type="contacts",
        use_cache=False
    )
    print(f"Contacts:\n{contacts['extracted_data']}\n")
    
    await redis.close()


# ============================================================================
# EXAMPLE 4: Content Classification
# ============================================================================

async def example_classification():
    """Classify content into custom categories."""
    print("\n" + "="*70)
    print("EXAMPLE 4: Content Classification")
    print("="*70)
    
    redis = create_redis_pool()
    use_case = ClassificationUseCase(redis)
    
    examples = [
        {
            "text": "Step-by-step guide to building a REST API with Python and FastAPI. Learn routing, validation, and deployment.",
            "categories": ["tutorial", "article", "blog", "news", "research"],
        },
        {
            "text": "Scientists discover new species of deep-sea fish near the Mariana Trench.",
            "categories": ["tutorial", "article", "blog", "news", "research"],
        },
        {
            "text": "My thoughts on why JavaScript frameworks are overrated in 2026.",
            "categories": ["opinion", "technical_analysis", "blog", "article", "tutorial"],
        },
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\nClassifying example {i}...")
        print(f"Text: {example['text'][:60]}...")
        
        result = await use_case.execute(
            text=example['text'],
            categories=example['categories'],
            use_cache=False
        )
        print(f"Classification: {result['classification']}")
    
    await redis.close()


# ============================================================================
# EXAMPLE 5: Building a Custom Pipeline
# ============================================================================

async def example_custom_pipeline():
    """Build a custom pipeline that chains multiple processors."""
    print("\n" + "="*70)
    print("EXAMPLE 5: Custom Pipeline (Text Statistics)")
    print("="*70)
    
    from app.framework.base import PipelineProcessor, ProcessingPipeline, ProcessorConfig, ProcessingContext
    
    class WordCountProcessor(PipelineProcessor):
        """Count words in text."""
        async def process(self, context: ProcessingContext):
            text = context.input_data.get("text", "")
            word_count = len(text.split())
            return {"word_count": word_count}
    
    class CharacterCountProcessor(PipelineProcessor):
        """Count characters in text."""
        async def process(self, context: ProcessingContext):
            text = context.input_data.get("text", "")
            char_count = len(text)
            return {"character_count": char_count}
    
    class ReadabilityProcessor(PipelineProcessor):
        """Estimate reading time."""
        async def process(self, context: ProcessingContext):
            word_count = context.get_result("word_count")
            if word_count:
                reading_time_min = max(1, word_count["word_count"] // 200)
                return {"reading_time_minutes": reading_time_min}
            return {"reading_time_minutes": 0}
    
    text = """
    The Python programming language has become increasingly popular for data science, 
    machine learning, and web development. Its simple syntax, extensive libraries, and 
    strong community support make it an ideal choice for both beginners and experienced developers.
    """ * 10
    
    pipeline = ProcessingPipeline("text_stats")
    pipeline.add_processor(WordCountProcessor(ProcessorConfig(name="word_count")))
    pipeline.add_processor(CharacterCountProcessor(ProcessorConfig(name="char_count")))
    pipeline.add_processor(ReadabilityProcessor(ProcessorConfig(name="readability")))
    
    context = await pipeline.execute({"text": text})
    
    print(f"Word Count: {context.get_result('word_count')}")
    print(f"Character Count: {context.get_result('char_count')}")
    print(f"Readability: {context.get_result('readability')}")


# ============================================================================
# EXAMPLE 6: Error Handling
# ============================================================================

async def example_error_handling():
    """Demonstrate error handling in use cases."""
    print("\n" + "="*70)
    print("EXAMPLE 6: Error Handling")
    print("="*70)
    
    redis = create_redis_pool()
    use_case = SummarizationUseCase(redis)
    
    try:
        print("\nAttempting to summarize without URL or text...")
        result = await use_case.execute(use_cache=False)
    except ValueError as e:
        print(f"✓ Caught expected error: {e}")
    
    try:
        print("\nAttempting to fetch invalid URL...")
        result = await use_case.execute(
            url="https://invalid-domain-that-does-not-exist-12345.com",
            use_cache=False
        )
    except Exception as e:
        print(f"✓ Caught expected error: {type(e).__name__}: {str(e)[:80]}...")
    
    await redis.close()


# ============================================================================
# Main Entry Point
# ============================================================================

async def main():
    """Run all examples."""
    print("\n" + "="*70)
    print("ASYNC PROCESSING FRAMEWORK - EXAMPLES & RECIPES")
    print("="*70)
    
    examples = [
        ("Summarization", example_summarization),
        ("Translation", example_translation),
        ("Information Extraction", example_extraction),
        ("Content Classification", example_classification),
        ("Custom Pipeline", example_custom_pipeline),
        ("Error Handling", example_error_handling),
    ]
    
    for name, example_func in examples:
        try:
            await example_func()
        except Exception as e:
            print(f"\n✗ Example '{name}' failed: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*70)
    print("EXAMPLES COMPLETED")
    print("="*70 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
