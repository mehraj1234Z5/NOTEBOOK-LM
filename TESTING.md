# Testing Guide - NotebookLM Chatbot POC

This guide provides test scenarios to verify all features work correctly.

## Prerequisites

- Complete SETUP.md first
- Have a valid OpenRouter API key configured in `.env`
- Have NotebookLM authentication set up
- Run the chatbot: `python run.py`

## Test Scenario 1: Basic Notebook Operations

### Test 1.1: List Current Notebooks

**Command:**
```
You: Show my notebooks
```

**Expected Output:**
```
Bot: Notebooks:
  • (any existing notebooks)
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 1.2: Create New Notebook

**Command:**
```
You: Create a notebook called Python Learning
```

**Expected Output:**
```
Bot: ✓ Created notebook: Python Learning
```

**Verification:**
- Run: `You: Show my notebooks`
- Should see "Python Learning" in the list

**Result:** ✓ PASS / ✗ FAIL

---

### Test 1.3: Create Another Notebook

**Command:**
```
You: Create a notebook called Data Science Research
```

**Expected Output:**
```
Bot: ✓ Created notebook: Data Science Research
```

**Result:** ✓ PASS / ✗ FAIL

---

## Test Scenario 2: Adding Sources

### Test 2.1: Add Website URL

**Command:**
```
You: Add https://www.wikipedia.org/wiki/Python_(programming_language) to Python Learning
```

**Expected Output:**
```
Bot: ✓ Added url source to Python Learning
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 2.2: Add YouTube URL

**Command:**
```
You: Add https://www.youtube.com/watch?v=kqtZrmDKwOc to Python Learning
```

**Expected Output:**
```
Bot: ✓ Added url source to Python Learning
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 2.3: Add Text Content

**Command:**
```
You: Add this text to Python Learning: Python is a high-level, general-purpose programming language. Its design philosophy emphasizes code readability with the use of significant indentation.
```

**Expected Output:**
```
Bot: ✓ Added text source to Python Learning
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 2.4: Add PDF File (if available)

**Preparation:**
- Save a PDF file to the project directory or local path
- Example: `C:\Users\Mehraj Begum\Downloads\sample.pdf`

**Command:**
```
You: Add C:\Users\Mehraj Begum\Downloads\sample.pdf to Python Learning
```

**Expected Output:**
```
Bot: ✓ Added pdf source to Python Learning
```

**Result:** ✓ PASS / ✗ FAIL

---

## Test Scenario 3: Asking Questions

### Test 3.1: Basic Question

**Command:**
```
You: What is Python used for?
```

**Expected Output:**
```
Bot: Response:
Python is used for web development, data science, artificial intelligence...
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 3.2: Summarization

**Command:**
```
You: Summarize Python Learning
```

**Expected Output:**
```
Bot: Response:
Python Learning covers the following topics:
- Definition of Python
- Programming concepts
- Use cases
...
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 3.3: Comparison Question

**Command:**
```
You: Compare Python with other programming languages
```

**Expected Output:**
```
Bot: Response:
Based on the sources in this notebook:
- Python vs JavaScript...
- Python vs Java...
```

**Result:** ✓ PASS / ✗ FAIL

---

## Test Scenario 4: Artifact Generation

### Test 4.1: Generate Report

**Command:**
```
You: Generate report for Python Learning
```

**Expected Output:**
```
Bot: ✓ Generated report for Python Learning
```

**Note:** The report will be generated on NotebookLM servers. Access via:
- NotebookLM web UI: https://notebooklm.google.com
- Look in the notebook for "Report" section

**Result:** ✓ PASS / ✗ FAIL

---

### Test 4.2: Generate Audio Overview

**Command:**
```
You: Generate audio for Python Learning
```

**Expected Output:**
```
Bot: ✓ Generated audio for Python Learning
```

**Verification:**
- Go to https://notebooklm.google.com
- Open "Python Learning" notebook
- Check Audio Overview section

**Result:** ✓ PASS / ✗ FAIL

---

### Test 4.3: Generate Slides

**Command:**
```
You: Generate slides for Python Learning
```

**Expected Output:**
```
Bot: ✓ Generated slides for Python Learning
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 4.4: Generate Quiz

**Command:**
```
You: Generate quiz for Python Learning
```

**Expected Output:**
```
Bot: ✓ Generated quiz for Python Learning
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 4.5: Generate Flashcards

**Command:**
```
You: Generate flashcards for Python Learning
```

**Expected Output:**
```
Bot: ✓ Generated flashcards for Python Learning
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 4.6: Generate Mind Map

**Command:**
```
You: Generate mind map for Python Learning
```

**Expected Output:**
```
Bot: ✓ Generated mind map for Python Learning
```

**Result:** ✓ PASS / ✗ FAIL

---

## Test Scenario 5: Help and Commands

### Test 5.1: Show Help

**Command:**
```
You: Help
```

**Expected Output:**
```
Bot: NotebookLM Chatbot - Available Commands:

1. Create Notebook
   "Create a notebook called <name>"
   Example: "Create a notebook called Diabetes Research"
...
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 5.2: Question Mark Help

**Command:**
```
You: ?
```

**Expected Output:**
```
Bot: (Same help text as Test 5.1)
```

**Result:** ✓ PASS / ✗ FAIL

---

## Test Scenario 6: Error Handling

### Test 6.1: Non-existent Notebook

**Command:**
```
You: Summarize Fake Notebook That Does Not Exist
```

**Expected Output:**
```
Bot: ✗ Failed to get response from notebook: Fake Notebook That Does Not Exist
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 6.2: Invalid Source URL

**Command:**
```
You: Add http://this-is-definitely-not-a-real-domain-12345.com to Python Learning
```

**Expected Output:**
```
Bot: ✓ Added url source to Python Learning
(May take longer to process if domain is invalid)
```

**Result:** ✓ PASS / ✗ FAIL

---

### Test 6.3: Exit Command

**Command:**
```
You: exit
```

**Expected Output:**
```
Bot: Goodbye!
(Chatbot closes)
```

**Result:** ✓ PASS / ✗ FAIL

---

## Test Scenario 7: Complex Workflows

### Workflow 7.1: Full Research Pipeline

```
# Create notebook
You: Create a notebook called Research Project

# Add multiple sources
You: Add https://www.wikipedia.org to Research Project
You: Add https://www.github.com to Research Project
You: Add Python is a popular programming language to Research Project

# Ask questions
You: What are the main topics in Research Project?

# Generate output
You: Generate report for Research Project
You: Generate quiz for Research Project
```

**Expected Output:**
```
✓ Created notebook: Research Project
✓ Added url source to Research Project
✓ Added url source to Research Project
✓ Added text source to Research Project

Response: The main topics include...

✓ Generated report for Research Project
✓ Generated quiz for Research Project
```

**Result:** ✓ PASS / ✗ FAIL

---

## Test Scenario 8: LLM Command Parsing

### Test 8.1: Natural Language Variations

Try these variations and verify they're understood:

```
You: Make me a notebook called Test
Bot: Should create "Test" notebook

You: I want to add a website to Test
Bot: Should prompt or request URL

You: Tell me about Test
Bot: Should ask questions about Test

You: Can you summarize Test for me?
Bot: Should summarize Test
```

**Result:** ✓ PASS / ✗ FAIL

---

## Performance Benchmarks

Run these benchmarks to track performance:

### Benchmark 1: Command Parsing Time

**Command:**
```
You: Create a notebook called Performance Test
```

**Measurement:**
- Note the time from input to response
- Expected: < 5 seconds
- Acceptable: 5-30 seconds
- Slow: > 30 seconds

**Result:** _____ seconds

---

### Benchmark 2: Source Addition Time

**Command:**
```
You: Add https://www.wikipedia.org to Performance Test
```

**Measurement:**
- Note the time from input to response
- Expected: < 10 seconds
- Acceptable: 10-30 seconds

**Result:** _____ seconds

---

### Benchmark 3: Question Response Time

**Command:**
```
You: Summarize Performance Test
```

**Measurement:**
- Note the time from input to response
- Expected: < 20 seconds
- Acceptable: 20-60 seconds

**Result:** _____ seconds

---

## Summary Test Results

| Feature | Status | Notes |
|---------|--------|-------|
| List Notebooks | ✓/✗ | |
| Create Notebook | ✓/✗ | |
| Add URL Source | ✓/✗ | |
| Add YouTube Source | ✓/✗ | |
| Add Text Source | ✓/✗ | |
| Add PDF Source | ✓/✗ | |
| Ask Questions | ✓/✗ | |
| Generate Report | ✓/✗ | |
| Generate Audio | ✓/✗ | |
| Generate Slides | ✓/✗ | |
| Generate Quiz | ✓/✗ | |
| Generate Flashcards | ✓/✗ | |
| Generate Mind Map | ✓/✗ | |
| LLM Command Parsing | ✓/✗ | |
| Help Command | ✓/✗ | |
| Error Handling | ✓/✗ | |

## Logging

All operations are logged to `logs/chatbot.log`:

```powershell
# View recent logs
Get-Content .\logs\chatbot.log -Tail 50

# Watch logs in real-time
Get-Content .\logs\chatbot.log -Tail 50 -Wait

# Search logs for errors
Select-String -Path .\logs\chatbot.log -Pattern "error" -CaseSensitive
```

## Known Issues and Workarounds

### Issue 1: Artifact Generation Appears to Hang

**Symptom:** After requesting artifact generation, no feedback appears for several minutes.

**Explanation:** Artifact generation is asynchronous. The API returns immediately, but generation happens server-side.

**Verification:** Check NotebookLM web UI to see if artifact is being generated.

---

### Issue 2: Question Response is Empty

**Symptom:** "Response: " with no content.

**Explanation:** Notebook sources may still be processing, or LLM returned empty response.

**Solution:** Wait a moment and try again.

---

### Issue 3: Source Adding Fails

**Symptom:** "✗ Failed to add source"

**Explanation:** 
- Notebook not found (check spelling)
- File doesn't exist (for PDFs)
- Network connection issue
- Source URL is invalid

**Solution:** Verify notebook name, check file path, test URL in browser.

---

## Cleanup

To remove test data:

```powershell
# Clear test notebooks (via NotebookLM web UI)
# OR via chatbot - ask for delete command (not yet implemented)

# Clear logs
Remove-Item .\logs\* -Force

# Keep test notebooks for demonstration
```

## Next Steps

After testing:

1. **Document your results** in a testing report
2. **Share feedback** on which features work best
3. **Try real notebooks** with your own data
4. **Explore customization** (change LLM model, add new commands)
5. **Extend functionality** (add downloading, scheduling, etc.)

---

## Questions?

If tests fail or you encounter issues:

1. Check `README.md` Troubleshooting section
2. Review `SETUP.md` for configuration issues  
3. Check `logs/chatbot.log` for error messages
4. Verify API keys are valid
5. Test internet connection
