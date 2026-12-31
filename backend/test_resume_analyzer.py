import inspect

from backend.orchestration.resume_analyzer import analyze_full_resume

print("Resume analyzer imported successfully!")
print("Function:", analyze_full_resume.__name__)
print(
    "Is coroutine:",
    inspect.iscoroutinefunction(analyze_full_resume)
)