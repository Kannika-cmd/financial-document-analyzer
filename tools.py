import os
import re
from dotenv import load_dotenv

load_dotenv()

from crewai_tools import SerperDevTool
from langchain_community.document_loaders import PyPDFLoader
from crewai.tools import tool

search_tool = SerperDevTool()


class FinancialDocumentTool:

    @staticmethod
    @tool("Financial Document Reader")
    def read_data_tool(path: str = "data/sample.pdf") -> str:
        """reads a pdf file and returns the full text content from it

        Args:
            path: path to the pdf file, defaults to data/sample.pdf

        Returns:
            str: extracted text from the pdf document
        """
        if not os.path.exists(path):
            return f"could not find file at {path}, please double check the path"

        try:
            loader = PyPDFLoader(file_path=path)
            pages = loader.load()
        except Exception as e:
            return f"ran into an error reading the pdf: {str(e)}"

        if not pages:
            return "pdf loaded but no pages were found"

        full_text = ""
        for page in pages:
            content = page.page_content
            while "\n\n" in content:
                content = content.replace("\n\n", "\n")
            full_text += content + "\n"

        if not full_text.strip():
            return "no text could be extracted from this document"

        return full_text.strip()


class InvestmentTool:

    @staticmethod
    @tool("Investment Analyzer")
    def analyze_investment_tool(financial_document_data: str) -> str:
        """cleans up the raw financial text before investment analysis

        Args:
            financial_document_data: raw extracted text from financial document

        Returns:
            str: cleaned version of the text
        """
        if not financial_document_data or not financial_document_data.strip():
            return "no financial data received for analysis"

        cleaned = re.sub(r' {2,}', ' ', financial_document_data)
        return cleaned


class RiskTool:

    @staticmethod
    @tool("Risk Assessment Tool")
    def create_risk_assessment_tool(financial_document_data: str) -> str:
        """scans document text for any risk related keywords

        Args:
            financial_document_data: raw text from the financial document

        Returns:
            str: summary of what risk terms were found
        """
        if not financial_document_data or not financial_document_data.strip():
            return "no data to assess for risks"

        risk_words = [
            "debt", "liability", "loss", "decline", "decrease",
            "risk", "uncertainty", "volatile", "negative", "deficit",
            "impairment", "litigation", "lawsuit", "restructuring",
            "layoff", "downturn"
        ]

        found = []
        lower_text = financial_document_data.lower()
        for word in risk_words:
            if word in lower_text:
                found.append(word)

        if found:
            return f"spotted these risk indicators in the doc: {', '.join(found)}. should dig into these areas."

        return "no obvious risk keywords found, but still good to do a thorough check"
