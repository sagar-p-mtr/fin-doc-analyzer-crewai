## Importing libraries and files
from crewai import Task

from agents import financial_analyst, verifier
from tools import search_tool, FinancialDocumentTool

## Creating a task to help solve user's query
analyze_document_task = Task(
    description="""Analyze the financial document thoroughly to address the user's query: {query}

Your analysis should:
1. Read and extract key financial data from the uploaded document
2. Identify important financial metrics (revenue, profit margins, debt ratios, etc.)
3. Analyze trends and patterns in the financial data
4. Provide context by researching current market conditions if relevant
5. Generate actionable insights based on the data
6. Address the specific aspects mentioned in the user's query

Focus on accuracy and cite specific numbers from the document to support your analysis.""",

    expected_output="""A comprehensive financial analysis report including:
- Executive Summary: Key findings in 2-3 sentences
- Financial Metrics: Important ratios and numbers extracted from the document
- Trend Analysis: Performance trends identified in the data
- Market Context: Relevant market conditions affecting the analysis
- Key Insights: Data-driven observations and conclusions
- Recommendations: Actionable suggestions based on the analysis
All conclusions should be supported by specific data points from the document.""",

    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

## Creating an investment analysis task
investment_analysis_task = Task(
    description="""Conduct a thorough investment analysis based on the financial document data.

Address the user's query: {query}

Your analysis should include:
1. Valuation assessment using appropriate metrics (P/E, P/B, DCF indicators)
2. Growth potential analysis based on historical data and projections
3. Competitive positioning within the industry
4. Cash flow analysis and dividend sustainability (if applicable)
5. Investment thesis with supporting evidence from the document
6. Risk-reward assessment for potential investors""",

    expected_output="""A detailed investment analysis report containing:
- Investment Summary: Overall investment outlook
- Valuation Analysis: Key valuation metrics and fair value assessment
- Growth Assessment: Revenue and earnings growth analysis
- Competitive Analysis: Market position and competitive advantages
- Financial Health: Balance sheet strength and cash flow quality
- Investment Recommendation: Buy/Hold/Sell thesis with supporting rationale
- Risk Factors: Key risks that could impact the investment
All recommendations must be grounded in data from the financial document.""",

    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

## Creating a risk assessment task
risk_assessment_task = Task(
    description="""Perform a comprehensive risk assessment of the entity based on the financial document.

Consider the user's specific concerns: {query}

Your assessment should cover:
1. Financial Risk: Liquidity, solvency, and leverage analysis
2. Operational Risk: Business model sustainability and cost structure
3. Market Risk: Industry dynamics and competitive pressures
4. Credit Risk: Debt levels and repayment capacity
5. Regulatory Risk: Compliance considerations
6. Strategic Risk: Long-term viability and growth challenges""",

    expected_output="""A structured risk assessment report including:
- Risk Summary: Overall risk rating (Low/Medium/High) with justification
- Financial Risk Analysis: Debt ratios, liquidity metrics, coverage ratios
- Operational Risk Factors: Key operational challenges and mitigants
- Market Risk Assessment: External factors affecting performance
- Risk Mitigation Strategies: Recommended approaches to manage identified risks
- Stress Test Scenarios: Impact analysis under adverse conditions
All assessments must reference specific data points from the financial document.""",

    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

## Creating a verification task
verification_task = Task(
    description="""Verify the uploaded document is a valid financial document and extract key metadata.

Verification steps:
1. Confirm the document contains financial data (income statements, balance sheets, etc.)
2. Identify the company/entity name and reporting period
3. Verify the document format and completeness
4. Extract key financial figures for validation
5. Flag any data quality issues or missing sections""",

    expected_output="""A verification report containing:
- Document Status: Valid/Invalid financial document
- Entity Information: Company name, reporting period, document type
- Document Structure: Sections identified (income statement, balance sheet, cash flow, etc.)
- Data Quality: Assessment of completeness and accuracy
- Key Figures Extracted: Main financial metrics for validation
- Issues Found: Any concerns or anomalies that need attention
Provide a clear assessment of whether the document is suitable for financial analysis.""",

    agent=verifier,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False
)