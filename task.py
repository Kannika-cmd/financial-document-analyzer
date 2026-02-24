from crewai import Task
from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from tools import FinancialDocumentTool, InvestmentTool, RiskTool


verification_task = Task(
    description=(
        "first things first, check if this is actually a financial document.\n"
        "use the document reader tool to read it, then look for things like:\n"
        "- revenue or earnings numbers\n"
        "- balance sheet items like assets, liabilities, equity\n"
        "- cash flow data\n"
        "- financial ratios or performance metrics\n"
        "- company name and what time period it covers\n\n"
        "give a clear yes or no on whether this is a valid financial document and explain why.\n"
        "user query for context: {query}"
    ),
    expected_output=(
        "a short verification report covering:\n"
        "1. whether the document is valid or not, and why\n"
        "2. what type of financial document it appears to be\n"
        "3. company name and reporting period\n"
        "4. what financial data was found in it\n"
        "5. a quick note on data quality and readability"
    ),
    agent=verifier,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)


analysis_task = Task(
    description=(
        "do a thorough analysis of the financial document to answer: {query}\n\n"
        "steps:\n"
        "1. read the full document using the document reader tool\n"
        "2. pull out the main financial numbers:\n"
        "   - revenue and how it changed compared to before\n"
        "   - gross profit, operating income, net income\n"
        "   - margins (gross, operating, net)\n"
        "   - eps if its there\n"
        "   - assets, liabilities, equity from the balance sheet\n"
        "   - operating cash flow and free cash flow\n"
        "   - debt levels\n"
        "3. note any major trends you see in the data\n"
        "4. highlight anything big that happened during this period\n"
        "5. directly answer the user query using what you found\n\n"
        "important: only use what is actually in the document. dont invent numbers."
    ),
    expected_output=(
        "a proper financial analysis report with these sections:\n\n"
        "executive summary - 3-4 sentences on overall financial health\n\n"
        "key metrics - actual figures from the document:\n"
        "revenue, net income, margins, cash flow, debt ratios etc\n\n"
        "trends - what is going up, what is going down, with actual numbers\n\n"
        "highlights - major events or announcements from the reporting period\n\n"
        "strengths - what the financials show as positives\n\n"
        "concerns - what the financials show as red flags\n\n"
        "answer to query - specific response to the question: {query}"
    ),
    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
    context=[verification_task]
)


investment_analysis_task = Task(
    description=(
        "based on the financial analysis, give your investment take.\n"
        "user query: {query}\n\n"
        "look at:\n"
        "- is growth going up or down\n"
        "- are margins improving or getting squeezed\n"
        "- is the balance sheet in good shape\n"
        "- is cash generation healthy\n\n"
        "give a buy hold or sell recommendation and back it up with numbers from the doc.\n"
        "keep everything grounded in the document. no outside opinions or random recommendations.\n"
        "add a disclaimer at the end that this is informational only."
    ),
    expected_output=(
        "an investment assessment with:\n\n"
        "summary - overall attractiveness in a couple sentences\n\n"
        "financial health score - strong moderate or weak with reasoning\n\n"
        "growth analysis - what the numbers say about growth trajectory\n\n"
        "positives - 3 to 5 reasons in favor from the document\n\n"
        "risks - 3 to 5 concerns from the document\n\n"
        "stance - buy hold or sell with clear reasoning from the data\n\n"
        "disclaimer - this is for informational purposes only, not financial advice, "
        "consult a licensed advisor before making any investment decisions"
    ),
    agent=investment_advisor,
    tools=[FinancialDocumentTool.read_data_tool, InvestmentTool.analyze_investment_tool],
    async_execution=False,
    context=[analysis_task]
)


risk_assessment_task = Task(
    description=(
        "do a risk assessment based on what you find in the financial document.\n"
        "user query context: {query}\n\n"
        "go through these risk types:\n"
        "- market risk: how exposed is this company to market swings\n"
        "- credit risk: can they handle their debt obligations\n"
        "- liquidity risk: can they cover short term needs\n"
        "- operational risk: any business model vulnerabilities\n"
        "- regulatory risk: any compliance issues mentioned\n\n"
        "rate each one low medium or high and show the evidence.\n"
        "dont exaggerate. dont minimize. just call it like you see it in the data."
    ),
    expected_output=(
        "a risk report with:\n\n"
        "overall risk rating - low medium or high with a short justification\n\n"
        "breakdown by risk type:\n"
        "market risk - rating and evidence from document\n"
        "credit risk - rating and evidence from document\n"
        "liquidity risk - rating and evidence from document\n"
        "operational risk - rating and evidence from document\n"
        "regulatory risk - rating and evidence from document\n\n"
        "top 3 risks - the biggest concerns with specific data backing them up\n\n"
        "trend - are risks getting better, staying the same, or getting worse\n\n"
        "mitigation suggestions - practical things that could reduce these risks"
    ),
    agent=risk_assessor,
    tools=[FinancialDocumentTool.read_data_tool, RiskTool.create_risk_assessment_tool],
    async_execution=False,
    context=[analysis_task]
)
