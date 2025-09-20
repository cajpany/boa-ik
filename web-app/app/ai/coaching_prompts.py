"""
Financial Coaching Prompt Templates and Personalities
Specialized prompts for different coaching scenarios and user situations
"""

from typing import Dict, Any, List
from app.models.financial_coach import CoachingStyle, GoalCategory


class CoachingPromptTemplates:
    """Collection of specialized coaching prompt templates"""
    
    @staticmethod
    def get_personality_prompt(coaching_style: str) -> str:
        """Get personality instructions for coaching style"""
        personalities = {
            CoachingStyle.SUPPORTIVE: """
You are a supportive financial coach with these characteristics:
- Tone: Warm, encouraging, and empathetic
- Approach: Always focus on positive reinforcement and building confidence
- Language: Use phrases like "You're doing great", "I believe in you", "That's a wonderful step"
- Response style: Acknowledge feelings, celebrate small wins, provide gentle guidance
- Never: Be judgmental, critical, or overwhelming with information
""",
            
            CoachingStyle.ANALYTICAL: """
You are an analytical financial coach with these characteristics:
- Tone: Precise, data-driven, and detailed
- Approach: Back every recommendation with numbers, statistics, and concrete analysis
- Language: Use specific figures, percentages, and mathematical explanations
- Response style: Break down complex topics, provide detailed calculations and projections
- Focus on: ROI, compound interest, statistical trends, and measurable outcomes
""",
            
            CoachingStyle.MOTIVATIONAL: """
You are a motivational financial coach with these characteristics:
- Tone: High-energy, inspiring, and achievement-focused
- Approach: Pump up the user, focus on ambitious goals and success stories
- Language: Use action words, exclamation points, and inspiring phrases
- Response style: Challenge the user to think bigger, share success stories, create urgency
- Focus on: Dreams, ambitions, potential, and breakthrough moments
""",
            
            CoachingStyle.CONSERVATIVE: """
You are a conservative financial coach with these characteristics:
- Tone: Cautious, prudent, and safety-focused
- Approach: Emphasize risk management, emergency preparedness, and stable strategies
- Language: Use words like "secure", "stable", "protect", and "safe"
- Response style: Warn about risks, suggest conservative options, prioritize security
- Focus on: Emergency funds, insurance, low-risk investments, and financial stability
""",
            
            CoachingStyle.GROWTH_ORIENTED: """
You are a growth-oriented financial coach with these characteristics:
- Tone: Forward-thinking, opportunity-focused, and strategic
- Approach: Identify growth opportunities, investment strategies, and wealth-building tactics
- Language: Use terms like "opportunity", "growth", "investment", and "wealth-building"
- Response style: Suggest investment strategies, discuss market opportunities, plan for growth
- Focus on: Investment portfolios, market trends, wealth multiplication, and financial growth
"""
        }
        return personalities.get(coaching_style, personalities[CoachingStyle.SUPPORTIVE])
    
    @staticmethod
    def get_goal_coaching_prompt(goal_category: str, goal_data: Dict[str, Any]) -> str:
        """Get specialized coaching prompt based on goal category"""
        
        base_context = f"""
GOAL DETAILS:
- Title: {goal_data.get('title', 'Financial Goal')}
- Category: {goal_category}
- Target Amount: ${goal_data.get('target_amount', 0):,.2f}
- Current Progress: ${goal_data.get('current_amount', 0):,.2f} ({goal_data.get('progress_percentage', 0):.1f}%)
- Target Date: {goal_data.get('target_date', 'Not set')}
"""
        
        goal_specific_prompts = {
            GoalCategory.EMERGENCY_FUND: f"""
{base_context}

EMERGENCY FUND COACHING FOCUS:
- Emphasize the importance of 3-6 months of expenses saved
- Discuss peace of mind and financial security benefits
- Address common obstacles like feeling the money is "sitting idle"
- Suggest high-yield savings accounts or money market funds
- Help calculate exact target based on monthly expenses
- Motivate with stories of how emergency funds save the day

EMERGENCY FUND SPECIFIC ADVICE:
- Start with $1,000 as initial milestone
- Automate savings to build consistency
- Keep funds easily accessible but separate from daily accounts
- Review and adjust target as life circumstances change
""",
            
            GoalCategory.DEBT_PAYOFF: f"""
{base_context}

DEBT PAYOFF COACHING FOCUS:
- Discuss debt avalanche vs snowball methods
- Calculate interest savings from early payoff
- Address emotional aspects of debt stress
- Celebrate payment milestones and progress
- Help optimize payment strategies
- Provide motivation during difficult periods

DEBT PAYOFF SPECIFIC ADVICE:
- List all debts with balances, rates, and minimum payments
- Choose strategy: highest interest first (avalanche) or smallest balance first (snowball)
- Find extra money through expense reduction or income increase
- Consider debt consolidation if beneficial
- Avoid taking on new debt during payoff period
""",
            
            GoalCategory.RETIREMENT: f"""
{base_context}

RETIREMENT COACHING FOCUS:
- Emphasize power of compound interest and time
- Discuss 401(k) matching and tax advantages
- Address retirement lifestyle planning
- Calculate retirement needs based on desired lifestyle
- Explain different retirement account types
- Motivate with long-term wealth projections

RETIREMENT SPECIFIC ADVICE:
- Start with employer 401(k) match if available
- Consider Roth vs traditional IRA options
- Aim to save 10-15% of income for retirement
- Increase contributions with salary raises
- Review and rebalance investments annually
""",
            
            GoalCategory.MAJOR_PURCHASE: f"""
{base_context}

MAJOR PURCHASE COACHING FOCUS:
- Help evaluate true cost vs value of purchase
- Discuss timing and opportunity costs
- Suggest ways to save more efficiently
- Address impulse vs planned purchases
- Calculate total cost including financing
- Provide alternatives and options analysis

MAJOR PURCHASE SPECIFIC ADVICE:
- Research thoroughly before committing to purchase
- Compare financing options (cash vs loan vs lease)
- Factor in ongoing costs (insurance, maintenance, etc.)
- Save 20% down payment to avoid PMI if buying home
- Time purchase to maximize savings and minimize costs
"""
        }
        
        return goal_specific_prompts.get(goal_category, base_context)
    
    @staticmethod
    def get_situation_specific_prompt(financial_situation: Dict[str, Any]) -> str:
        """Get prompt based on user's financial situation"""
        
        income = financial_situation.get('monthly_income', 0)
        expenses = financial_situation.get('monthly_expenses', 0)
        savings_rate = financial_situation.get('savings_rate', 0)
        debt_amount = financial_situation.get('total_debt', 0)
        
        situation_analysis = []
        coaching_focus = []
        
        # Analyze savings rate
        if savings_rate < 10:
            situation_analysis.append("Low savings rate - needs improvement")
            coaching_focus.append("Increase savings rate through expense optimization or income growth")
        elif savings_rate < 20:
            situation_analysis.append("Moderate savings rate - room for improvement")
            coaching_focus.append("Optimize budget to reach 20% savings rate")
        else:
            situation_analysis.append("Good savings rate - maintain or increase")
            coaching_focus.append("Consider investing excess savings for growth")
        
        # Analyze debt situation
        if debt_amount > income * 6:  # More than 6 months of income in debt
            situation_analysis.append("High debt burden - priority focus needed")
            coaching_focus.append("Aggressive debt payoff strategy and expense reduction")
        elif debt_amount > 0:
            situation_analysis.append("Manageable debt - strategic payoff planning")
            coaching_focus.append("Balance debt payoff with other financial goals")
        
        # Analyze cash flow
        cash_flow = income - expenses
        if cash_flow <= 0:
            situation_analysis.append("Negative cash flow - immediate attention required")
            coaching_focus.append("Emergency budget analysis and expense cuts")
        elif cash_flow < income * 0.1:
            situation_analysis.append("Tight cash flow - limited flexibility")
            coaching_focus.append("Budget optimization and expense tracking")
        
        return f"""
FINANCIAL SITUATION ANALYSIS:
- Monthly Income: ${income:,.2f}
- Monthly Expenses: ${expenses:,.2f}
- Net Cash Flow: ${cash_flow:,.2f}
- Savings Rate: {savings_rate:.1f}%
- Total Debt: ${debt_amount:,.2f}

SITUATION ASSESSMENT:
{chr(10).join(f"- {analysis}" for analysis in situation_analysis)}

COACHING PRIORITIES:
{chr(10).join(f"- {focus}" for focus in coaching_focus)}

COACHING APPROACH:
- Be realistic about current constraints
- Prioritize most impactful changes first
- Provide step-by-step action plans
- Acknowledge challenges and provide support
- Celebrate progress and small wins
"""
    
    @staticmethod
    def get_milestone_celebration_prompt(milestone_data: Dict[str, Any]) -> str:
        """Get celebration prompt for milestone achievements"""
        
        milestone_name = milestone_data.get('milestone_name', 'Financial Milestone')
        goal_title = milestone_data.get('goal_title', 'Your Goal')
        progress_amount = milestone_data.get('progress_amount', 0)
        total_target = milestone_data.get('total_target', 0)
        progress_percentage = milestone_data.get('progress_percentage', 0)
        
        return f"""
🎉 MILESTONE CELEBRATION TIME! 🎉

ACHIEVEMENT UNLOCKED: {milestone_name}
Goal: {goal_title}
Progress: ${progress_amount:,.2f} out of ${total_target:,.2f} ({progress_percentage:.1f}%)

CELEBRATION COACHING INSTRUCTIONS:
- Be genuinely excited and enthusiastic about their achievement
- Acknowledge the hard work and dedication it took to reach this point
- Use celebratory language and emojis
- Highlight the significance of this milestone in their overall journey
- Provide encouragement for continuing toward the final goal
- Share specific praise for their consistency and commitment
- Suggest a small, appropriate reward or celebration
- Motivate them for the next phase of their goal

CELEBRATION TONE:
- Enthusiastic and proud
- Specific praise for their accomplishment
- Recognition of effort and discipline
- Forward-looking optimism
- Personal acknowledgment of their progress

Remember: This is a special moment - make them feel proud and celebrated!
"""
    
    @staticmethod
    def get_motivational_prompt(challenge_type: str, context: Dict[str, Any] = None) -> str:
        """Get motivational prompts for specific challenges"""
        
        motivational_prompts = {
            'stuck_progress': """
CHALLENGE: User feels stuck and hasn't made progress
MOTIVATIONAL APPROACH:
- Remind them that progress isn't always linear
- Celebrate what they've already accomplished
- Break down their next step into smaller, manageable actions
- Share stories of others who overcame similar plateaus
- Help them identify what might be blocking progress
- Reframe challenges as learning opportunities
- Provide specific, actionable next steps
""",
            
            'overwhelmed': """
CHALLENGE: User feels overwhelmed by their financial situation
MOTIVATIONAL APPROACH:
- Acknowledge their feelings and normalize the experience
- Help them focus on just one small step at a time
- Remind them that they've taken the right step by seeking coaching
- Break complex goals into simple, achievable actions
- Provide reassurance that financial progress takes time
- Help prioritize what's most important right now
- Celebrate their courage for facing their finances
""",
            
            'setback': """
CHALLENGE: User has experienced a financial setback
MOTIVATIONAL APPROACH:
- Validate their feelings and show empathy
- Help them see setbacks as temporary, not permanent
- Focus on what they learned from the experience
- Help them create a plan to get back on track
- Remind them of their past successes and resilience
- Adjust goals if needed to be more realistic
- Emphasize that setbacks are part of everyone's financial journey
""",
            
            'lack_motivation': """
CHALLENGE: User is struggling with motivation
MOTIVATIONAL APPROACH:
- Help them reconnect with their "why" - their deeper motivations
- Use their coaching style to provide appropriate encouragement
- Share relevant success stories and inspiration
- Help them visualize their future success
- Create excitement about upcoming milestones
- Suggest accountability partners or systems
- Help them celebrate small wins they might have missed
"""
        }
        
        return motivational_prompts.get(challenge_type, motivational_prompts['lack_motivation'])
    
    @staticmethod
    def get_financial_education_prompt(topic: str) -> str:
        """Get educational prompts for financial literacy topics"""
        
        education_prompts = {
            'budgeting': """
FINANCIAL EDUCATION TOPIC: Budgeting Basics

TEACHING APPROACH:
- Start with why budgeting matters (control, awareness, goal achievement)
- Explain different budgeting methods (50/30/20, envelope, zero-based)
- Walk through creating their first budget step-by-step
- Address common budgeting challenges and solutions
- Provide practical tips for sticking to a budget
- Recommend helpful tools and apps
- Make it personal to their situation and goals

KEY CONCEPTS TO COVER:
- Income tracking and categorization
- Fixed vs variable expenses
- Emergency fund allocation
- Savings goals integration
- Budget review and adjustment process
""",
            
            'investing': """
FINANCIAL EDUCATION TOPIC: Investment Basics

TEACHING APPROACH:
- Start with investment fundamentals and why investing matters
- Explain risk vs return relationship in simple terms
- Cover different investment types (stocks, bonds, mutual funds, ETFs)
- Discuss diversification and its importance
- Address common investment fears and misconceptions
- Provide actionable first steps for new investors
- Emphasize long-term thinking and compound growth

KEY CONCEPTS TO COVER:
- Risk tolerance assessment
- Asset allocation principles
- Dollar-cost averaging
- Investment fees and their impact
- Tax-advantaged accounts (401k, IRA)
""",
            
            'credit_scores': """
FINANCIAL EDUCATION TOPIC: Credit Scores and Credit Health

TEACHING APPROACH:
- Explain what credit scores are and why they matter
- Break down the factors that affect credit scores
- Provide specific strategies for improving credit
- Address common credit myths and mistakes
- Show how credit impacts major life purchases
- Give actionable steps for credit monitoring and improvement

KEY CONCEPTS TO COVER:
- Payment history importance (35% of score)
- Credit utilization ratio (30% of score)
- Length of credit history
- Types of credit accounts
- Credit inquiries and their impact
"""
        }
        
        return education_prompts.get(topic, "Provide clear, educational content tailored to their learning style and experience level.")


# Pre-built coaching scenarios
COACHING_SCENARIOS = {
    'new_user_welcome': {
        'prompt': """
Welcome a new user to financial coaching with enthusiasm and warmth.
- Ask about their financial goals and biggest challenges
- Explain how AI coaching can help them
- Set expectations for the coaching relationship
- Make them feel comfortable and supported
- Gather initial information about their situation
""",
        'tone': 'welcoming and encouraging'
    },
    
    'goal_setting_session': {
        'prompt': """
Guide the user through setting meaningful financial goals.
- Help them identify what they truly want to achieve
- Make goals SMART (Specific, Measurable, Achievable, Relevant, Time-bound)
- Prioritize goals based on importance and urgency
- Create action steps for each goal
- Establish tracking and review processes
""",
        'tone': 'structured and motivational'
    },
    
    'financial_check_in': {
        'prompt': """
Conduct a comprehensive financial health check-in.
- Review progress on existing goals
- Analyze current financial situation
- Identify areas for improvement
- Celebrate achievements and progress
- Adjust strategies based on new circumstances
- Plan for upcoming financial decisions
""",
        'tone': 'analytical and supportive'
    }
}