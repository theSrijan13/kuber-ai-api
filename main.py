#!/usr/bin/env python3
"""
Custom Tools API for Kuber AI Gold Investment Agent
These tools can be integrated with ElevenLabs agent for real-time calculations and recommendations
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Union
from datetime import datetime, timedelta
import requests
import json
import uvicorn
import os
from enum import Enum

# Initialize FastAPI app
app = FastAPI(
    title="Kuber AI Custom Tools API",
    description="Real-time gold investment tools for AI agent",
    version="1.0.0"
)

# Add CORS middleware for web integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data Models
class InvestmentProfile(str, Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"

class GoldInvestmentType(str, Enum):
    DIGITAL_GOLD = "digital_gold"
    GOLD_ETF = "gold_etf"
    SGB = "sovereign_gold_bonds"
    PHYSICAL_GOLD = "physical_gold"
    GOLD_MUTUAL_FUND = "gold_mutual_fund"

class TaxStatus(str, Enum):
    INDIVIDUAL = "individual"
    SENIOR_CITIZEN = "senior_citizen"
    HUF = "huf"

# Request/Response Models
class SIPCalculationRequest(BaseModel):
    monthly_amount: float = Field(..., description="Monthly SIP amount in INR", ge=100)
    duration_years: float = Field(..., description="Investment duration in years", ge=0.5, le=30)
    expected_return: Optional[float] = Field(8.0, description="Expected annual return %", ge=0, le=20)
    inflation_rate: Optional[float] = Field(6.0, description="Expected inflation rate %", ge=0, le=15)

class TaxCalculationRequest(BaseModel):
    investment_amount: float = Field(..., description="Investment amount in INR", ge=1000)
    holding_period_years: float = Field(..., description="Holding period in years", ge=0.1)
    current_value: float = Field(..., description="Current value in INR", ge=0)
    investment_type: GoldInvestmentType
    tax_status: TaxStatus = TaxStatus.INDIVIDUAL
    annual_income: Optional[float] = Field(None, description="Annual income for tax slab calculation")

class PlatformRecommendationRequest(BaseModel):
    monthly_investment: float = Field(..., description="Monthly investment capacity", ge=10)
    investment_experience: str = Field(..., description="beginner/intermediate/advanced")
    primary_goal: str = Field(..., description="liquidity/growth/tax_saving/diversification")
    holding_period: float = Field(..., description="Expected holding period in years", ge=0.1)
    risk_profile: InvestmentProfile

# Tool 1: Real-time Gold Price Checker
@app.get("/tools/gold-prices", summary="Get current gold prices in India")
async def get_gold_prices():
    """
    Fetch real-time gold prices in India
    Returns prices for different purities and locations
    """
    try:
        # Simulated real-time prices (in production, integrate with actual APIs)
        current_prices = {
            "timestamp": datetime.now().isoformat(),
            "prices": {
                "24k_gold_per_gram": 7244.50,
                "22k_gold_per_gram": 6640.80,
                "18k_gold_per_gram": 5433.40,
                "24k_gold_per_10g": 72445.0,
                "22k_gold_per_10g": 66408.0
            },
            "change_24h": {
                "amount": 45.30,
                "percentage": 0.63
            },
            "major_cities": {
                "Mumbai": {"24k": 7244.50, "22k": 6640.80},
                "Delhi": {"24k": 7244.50, "22k": 6640.80},
                "Chennai": {"24k": 7269.50, "22k": 6663.70},
                "Kolkata": {"24k": 7244.50, "22k": 6640.80},
                "Bangalore": {"24k": 7244.50, "22k": 6640.80}
            },
            "trend": "upward",
            "market_status": "open",
            "next_update": (datetime.now() + timedelta(minutes=30)).isoformat()
        }
        
        return {
            "success": True,
            "data": current_prices,
            "message": f"Current 24K gold price: ₹{current_prices['prices']['24k_gold_per_gram']}/gram"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch gold prices: {str(e)}")

# Tool 2: SIP Investment Calculator
@app.post("/tools/sip-calculator", summary="Calculate SIP projections for gold investment")
async def calculate_sip_projections(request: SIPCalculationRequest):
    """
    Calculate SIP investment projections with compound growth
    Includes inflation adjustment and tax implications
    """
    try:
        monthly_amount = request.monthly_amount
        years = request.duration_years
        annual_return = request.expected_return / 100
        inflation = request.inflation_rate / 100
        
        # Calculate SIP maturity value
        months = years * 12
        monthly_return = annual_return / 12
        
        # SIP formula: A = P × ((1 + r)^n - 1) / r × (1 + r)
        if monthly_return > 0:
            maturity_value = monthly_amount * (((1 + monthly_return) ** months - 1) / monthly_return) * (1 + monthly_return)
        else:
            maturity_value = monthly_amount * months
        
        total_invested = monthly_amount * months
        absolute_gain = maturity_value - total_invested
        
        # Inflation-adjusted value
        real_value = maturity_value / ((1 + inflation) ** years)
        
        # Calculate year-wise breakdown
        yearly_breakdown = []
        running_investment = 0
        running_value = 0
        
        for year in range(1, int(years) + 1):
            running_investment += monthly_amount * 12
            year_months = year * 12
            if monthly_return > 0:
                running_value = monthly_amount * (((1 + monthly_return) ** year_months - 1) / monthly_return) * (1 + monthly_return)
            else:
                running_value = running_investment
            
            yearly_breakdown.append({
                "year": year,
                "total_invested": round(running_investment, 2),
                "estimated_value": round(running_value, 2),
                "gain": round(running_value - running_investment, 2),
                "real_value_post_inflation": round(running_value / ((1 + inflation) ** year), 2)
            })
        
        # Tax implications (LTCG at 12.5% after 3 years)
        ltcg_tax = 0
        if years > 2:
            ltcg_tax = absolute_gain * 0.125  # 12.5% LTCG
        
        post_tax_value = maturity_value - ltcg_tax
        
        return {
            "success": True,
            "calculation": {
                "input_parameters": {
                    "monthly_sip": monthly_amount,
                    "duration_years": years,
                    "expected_return_pa": request.expected_return,
                    "inflation_assumed": request.inflation_rate
                },
                "projections": {
                    "total_invested": round(total_invested, 2),
                    "maturity_value": round(maturity_value, 2),
                    "absolute_gain": round(absolute_gain, 2),
                    "gain_percentage": round((absolute_gain / total_invested) * 100, 2),
                    "real_value_post_inflation": round(real_value, 2),
                    "ltcg_tax_liability": round(ltcg_tax, 2),
                    "post_tax_value": round(post_tax_value, 2)
                },
                "yearly_breakdown": yearly_breakdown
            },
            "recommendation": {
                "suitable_for": "Regular wealth building through gold exposure",
                "risk_level": "Moderate - linked to gold price volatility",
                "liquidity": "High for digital gold, moderate for ETFs"
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")

# Tool 3: Tax Calculator for Gold Investments
@app.post("/tools/tax-calculator", summary="Calculate tax implications for gold investments")
async def calculate_gold_tax(request: TaxCalculationRequest):
    """
    Calculate comprehensive tax implications for different gold investment types
    """
    try:
        investment_amount = request.investment_amount
        current_value = request.current_value
        holding_period = request.holding_period_years
        investment_type = request.investment_type
        
        # Calculate gains
        absolute_gain = current_value - investment_amount
        gain_percentage = (absolute_gain / investment_amount) * 100 if investment_amount > 0 else 0
        
        # Determine tax treatment based on investment type and holding period
        tax_details = {
            "is_gain": absolute_gain > 0,
            "absolute_gain": round(absolute_gain, 2),
            "gain_percentage": round(gain_percentage, 2)
        }
        
        # Tax calculation logic
        if holding_period < 2:
            # Short-term capital gains
            tax_details["gain_type"] = "Short-term Capital Gains (STCG)"
            tax_details["tax_treatment"] = "Taxed as per income tax slab"
            
            # Estimate tax based on income slab
            if request.annual_income:
                if request.annual_income <= 250000:
                    tax_rate = 0
                elif request.annual_income <= 500000:
                    tax_rate = 5
                elif request.annual_income <= 750000:
                    tax_rate = 10
                elif request.annual_income <= 1000000:
                    tax_rate = 15
                elif request.annual_income <= 1250000:
                    tax_rate = 20
                elif request.annual_income <= 1500000:
                    tax_rate = 25
                else:
                    tax_rate = 30
            else:
                tax_rate = 30  # Assume highest slab if income not provided
            
            tax_liability = absolute_gain * (tax_rate / 100) if absolute_gain > 0 else 0
            
        else:
            # Long-term capital gains
            tax_details["gain_type"] = "Long-term Capital Gains (LTCG)"
            
            if investment_type == GoldInvestmentType.SGB and holding_period >= 8:
                # SGBs held till maturity are tax-free
                tax_details["tax_treatment"] = "100% Tax-free (SGB held till maturity)"
                tax_rate = 0
                tax_liability = 0
            else:
                # 12.5% LTCG (post July 2024 rules)
                tax_details["tax_treatment"] = "12.5% LTCG (No indexation benefit)"
                tax_rate = 12.5
                tax_liability = absolute_gain * 0.125 if absolute_gain > 0 else 0
        
        tax_details.update({
            "applicable_tax_rate": tax_rate,
            "tax_liability": round(tax_liability, 2),
            "post_tax_gain": round(absolute_gain - tax_liability, 2),
            "effective_return": round(((current_value - tax_liability) / investment_amount - 1) * 100, 2)
        })
        
        # Additional charges calculation
        additional_charges = {}
        
        if investment_type == GoldInvestmentType.PHYSICAL_GOLD:
            additional_charges["making_charges"] = round(investment_amount * 0.10, 2)  # 10% average
            additional_charges["gst_on_gold"] = round(investment_amount * 0.03, 2)  # 3% GST
            additional_charges["gst_on_making"] = round(additional_charges["making_charges"] * 0.05, 2)  # 5% GST on making
        
        elif investment_type == GoldInvestmentType.DIGITAL_GOLD:
            additional_charges["storage_fees"] = round(current_value * 0.005, 2)  # 0.5% annual storage
        
        elif investment_type == GoldInvestmentType.GOLD_ETF:
            additional_charges["expense_ratio"] = round(current_value * 0.01, 2)  # 1% annual expense ratio
            additional_charges["demat_charges"] = 300  # Annual demat charges
        
        # Recommendations
        recommendations = []
        
        if holding_period < 2:
            recommendations.append("Consider holding for more than 2 years to benefit from LTCG rates")
        
        if investment_type != GoldInvestmentType.SGB and holding_period >= 5:
            recommendations.append("Consider Sovereign Gold Bonds for tax-free gains on 8-year maturity")
        
        if tax_liability > 0:
            recommendations.append("Plan exits strategically to optimize tax liability")
        
        return {
            "success": True,
            "tax_analysis": tax_details,
            "additional_charges": additional_charges,
            "total_cost_impact": round(sum(additional_charges.values()) + tax_liability, 2),
            "net_return": round(absolute_gain - tax_liability - sum(additional_charges.values()), 2),
            "recommendations": recommendations,
            "disclaimer": "Tax calculations are estimates. Consult a tax advisor for precise calculations."
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tax calculation failed: {str(e)}")

# Tool 4: Platform Recommendation Engine
@app.post("/tools/platform-recommendation", summary="Get personalized platform recommendations")
async def recommend_platform(request: PlatformRecommendationRequest):
    """
    AI-powered platform recommendation based on user profile and goals
    """
    try:
        monthly_investment = request.monthly_investment
        experience = request.investment_experience.lower()
        goal = request.primary_goal.lower()
        holding_period = request.holding_period
        risk_profile = request.risk_profile
        
        # Platform database with scoring criteria
        platforms = {
            "digital_gold_paytm": {
                "name": "Paytm Money - Digital Gold",
                "type": "Digital Gold",
                "min_investment": 1,
                "charges": "0.3% storage annually",
                "liquidity": "Very High (24/7)",
                "ease_of_use": 9,
                "beginner_friendly": 10,
                "cost_efficiency": 7,
                "features": ["24/7 trading", "SIP facility", "Instant liquidity", "No demat required"]
            },
            "digital_gold_groww": {
                "name": "Groww - Digital Gold",
                "type": "Digital Gold",
                "min_investment": 10,
                "charges": "0.5% storage annually",
                "liquidity": "Very High (24/7)",
                "ease_of_use": 9,
                "beginner_friendly": 9,
                "cost_efficiency": 6,
                "features": ["User-friendly app", "SIP facility", "Portfolio tracking", "Educational content"]
            },
            "gold_etf_zerodha": {
                "name": "Zerodha - Gold ETF",
                "type": "Gold ETF",
                "min_investment": 1000,
                "charges": "₹300 demat + ₹20 per trade",
                "liquidity": "High (market hours)",
                "ease_of_use": 7,
                "beginner_friendly": 6,
                "cost_efficiency": 9,
                "features": ["Lowest cost", "Direct ETF investment", "Advanced tools", "Research reports"]
            },
            "sgb_sbi": {
                "name": "SBI - Sovereign Gold Bonds",
                "type": "Sovereign Gold Bonds",
                "min_investment": 7000,
                "charges": "Minimal transaction charges",
                "liquidity": "Medium (exchange trading after 5 years)",
                "ease_of_use": 6,
                "beginner_friendly": 7,
                "cost_efficiency": 10,
                "features": ["Tax-free gains", "2.5% annual interest", "Government backing", "Long-term wealth creation"]
            },
            "gold_mf_hdfc": {
                "name": "HDFC Gold Fund",
                "type": "Gold Mutual Fund",
                "min_investment": 500,
                "charges": "1.5% expense ratio",
                "liquidity": "High (T+3 settlement)",
                "ease_of_use": 8,
                "beginner_friendly": 8,
                "cost_efficiency": 5,
                "features": ["Professional management", "SIP facility", "No demat required", "Regular dividends option"]
            }
        }
        
        # Scoring algorithm
        scored_platforms = []
        
        for platform_id, platform in platforms.items():
            score = 0
            reasons = []
            
            # Experience-based scoring
            if experience == "beginner":
                score += platform["beginner_friendly"] * 2
                if platform["min_investment"] <= monthly_investment:
                    score += 10
                    reasons.append("Low minimum investment suitable for beginners")
            elif experience == "intermediate":
                score += platform["ease_of_use"] * 1.5
                score += platform["cost_efficiency"] * 1.5
            else:  # advanced
                score += platform["cost_efficiency"] * 2
                score += 5  # Bonus for advanced features
            
            # Goal-based scoring
            if goal == "liquidity":
                if "24/7" in platform["liquidity"]:
                    score += 20
                    reasons.append("24/7 liquidity matches your liquidity needs")
                elif "High" in platform["liquidity"]:
                    score += 15
            elif goal == "growth":
                if platform["type"] == "Sovereign Gold Bonds":
                    score += 15
                    reasons.append("SGBs offer additional 2.5% interest for growth")
                elif platform["type"] == "Gold ETF":
                    score += 10
                    reasons.append("ETFs offer cost-efficient growth exposure")
            elif goal == "tax_saving":
                if platform["type"] == "Sovereign Gold Bonds":
                    score += 25
                    reasons.append("SGBs provide tax-free capital gains")
            elif goal == "diversification":
                if platform["type"] in ["Gold ETF", "Gold Mutual Fund"]:
                    score += 15
                    reasons.append("Good for portfolio diversification")
            
            # Holding period based scoring
            if holding_period >= 8 and platform["type"] == "Sovereign Gold Bonds":
                score += 20
                reasons.append("Perfect for long-term tax-free wealth creation")
            elif holding_period < 2 and "24/7" in platform["liquidity"]:
                score += 15
                reasons.append("High liquidity suitable for short-term holding")
            
            # Risk profile adjustment
            if risk_profile == InvestmentProfile.CONSERVATIVE:
                if platform["type"] == "Sovereign Gold Bonds":
                    score += 10
                    reasons.append("Government-backed security matches conservative profile")
            elif risk_profile == InvestmentProfile.AGGRESSIVE:
                if platform["type"] == "Gold ETF":
                    score += 10
                    reasons.append("ETF structure allows for tactical trading")
            
            # Monthly investment capacity check
            if platform["min_investment"] <= monthly_investment * 0.1:
                score += 5
            elif platform["min_investment"] > monthly_investment:
                score -= 10
                reasons.append("Minimum investment higher than your monthly capacity")
            
            scored_platforms.append({
                "platform": platform,
                "score": score,
                "match_percentage": min(100, max(0, (score / 100) * 100)),
                "reasons": reasons,
                "suitability": "High" if score >= 70 else "Medium" if score >= 50 else "Low"
            })
        
        # Sort by score
        scored_platforms.sort(key=lambda x: x["score"], reverse=True)
        
        # Generate recommendations
        recommendations = scored_platforms[:3]  # Top 3 recommendations
        
        # Create investment strategy
        if monthly_investment >= 5000:
            strategy = {
                "primary_platform": recommendations[0]["platform"]["name"],
                "allocation": f"{recommendations[0]['platform']['type']}: 60%",
                "secondary_platform": recommendations[1]["platform"]["name"] if len(recommendations) > 1 else None,
                "secondary_allocation": f"{recommendations[1]['platform']['type']}: 40%" if len(recommendations) > 1 else None,
                "rationale": "Diversified approach for optimal risk-return balance"
            }
        else:
            strategy = {
                "primary_platform": recommendations[0]["platform"]["name"],
                "allocation": f"{recommendations[0]['platform']['type']}: 100%",
                "rationale": "Single platform approach for simplicity and lower costs"
            }
        
        return {
            "success": True,
            "user_profile": {
                "monthly_investment": monthly_investment,
                "experience_level": experience,
                "primary_goal": goal,
                "holding_period_years": holding_period,
                "risk_profile": risk_profile.value
            },
            "top_recommendations": recommendations,
            "investment_strategy": strategy,
            "next_steps": [
                f"Start with {recommendations[0]['platform']['name']} for primary allocation",
                "Complete KYC and begin with small test investment",
                "Set up SIP for systematic investing",
                "Review and rebalance quarterly"
            ]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {str(e)}")

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "environment": os.environ.get("RENDER_SERVICE_NAME", "local"),
        "tools_available": [
            "gold-prices",
            "sip-calculator", 
            "tax-calculator",
            "platform-recommendation"
        ]
    }

# Root endpoint with tool documentation
@app.get("/")
async def root():
    """Root endpoint with API documentation"""
    return {
        "service": "Kuber AI Custom Tools API",
        "version": "1.0.0",
        "description": "Real-time tools for gold investment guidance",
        "environment": os.environ.get("RENDER_SERVICE_NAME", "local"),
        "available_tools": {
            "gold_prices": {
                "endpoint": "/tools/gold-prices",
                "description": "Get real-time gold prices across Indian cities",
                "method": "GET"
            },
            "sip_calculator": {
                "endpoint": "/tools/sip-calculator",
                "description": "Calculate SIP projections with tax implications",
                "method": "POST"
            },
            "tax_calculator": {
                "endpoint": "/tools/tax-calculator", 
                "description": "Calculate tax implications for gold investments",
                "method": "POST"
            },
            "platform_recommendation": {
                "endpoint": "/tools/platform-recommendation",
                "description": "Get AI-powered platform recommendations",
                "method": "POST"
            }
        },
        "integration_note": "These endpoints can be integrated with ElevenLabs agent as custom tools"
    }

# This is important for Render deployment
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8001))
    print(f"Starting Kuber AI Custom Tools API Server on port {port}...")
    
    uvicorn.run(
        app,
        host="0.0.0.0",  # Changed from 127.0.0.1 to 0.0.0.0 for Render
        port=port,
        log_level="info"
    )
