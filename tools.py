## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

from crewai.tools import tool
from crewai_tools import SerperDevTool
from langchain_community.document_loaders import PyPDFLoader

## Creating search tool
search_tool = SerperDevTool()

## Creating custom pdf reader tool
class FinancialDocumentTool:
    """Tools for reading and processing financial documents."""
    
    @staticmethod
    @tool("read_financial_document")
    def read_data_tool(path: str = 'data/sample.pdf') -> str:
        """Tool to read data from a PDF financial document.

        Args:
            path: Path of the PDF file to read. Defaults to 'data/sample.pdf'.

        Returns:
            str: Full content of the financial document.
        """
        try:
            loader = PyPDFLoader(file_path=path)
            docs = loader.load()

            full_report = ""
            for data in docs:
                # Clean and format the financial document data
                content = data.page_content
                
                # Remove extra whitespaces and format properly
                content = content.replace("\n\n", "\n").strip()
                    
                full_report += content + "\n"
                
            return full_report if full_report else "No content found in the document."
        except Exception as e:
            return f"Error reading document: {str(e)}"


## Creating Investment Analysis Tool
class InvestmentTool:
    """Tools for investment analysis."""
    
    @staticmethod
    @tool("analyze_investment")
    def analyze_investment_tool(financial_document_data: str) -> str:
        """Analyze financial document data for investment insights.
        
        Args:
            financial_document_data: The financial document text to analyze.
            
        Returns:
            str: Investment analysis results.
        """
        # Process and analyze the financial document data
        processed_data = financial_document_data.strip()
        
        # Clean up the data format - remove double spaces
        while "  " in processed_data:
            processed_data = processed_data.replace("  ", " ")
        
        # Basic analysis metrics
        analysis = {
            "document_length": len(processed_data),
            "word_count": len(processed_data.split()),
            "status": "Document processed successfully"
        }
        
        return f"Investment Analysis Complete:\n- Document Length: {analysis['document_length']} characters\n- Word Count: {analysis['word_count']} words\n- Status: {analysis['status']}"


## Creating Risk Assessment Tool  
class RiskTool:
    """Tools for risk assessment."""
    
    @staticmethod
    @tool("assess_risk")
    def create_risk_assessment_tool(financial_document_data: str) -> str:
        """Create a risk assessment from financial document data.
        
        Args:
            financial_document_data: The financial document text to assess.
            
        Returns:
            str: Risk assessment results.
        """
        # Basic risk assessment logic
        data = financial_document_data.lower()
        
        risk_indicators = {
            "debt": data.count("debt") + data.count("liability"),
            "revenue_mentions": data.count("revenue") + data.count("income"),
            "risk_mentions": data.count("risk"),
            "growth_mentions": data.count("growth") + data.count("increase")
        }
        
        return f"Risk Assessment Complete:\n- Debt/Liability mentions: {risk_indicators['debt']}\n- Revenue/Income mentions: {risk_indicators['revenue_mentions']}\n- Risk mentions: {risk_indicators['risk_mentions']}\n- Growth mentions: {risk_indicators['growth_mentions']}"