export const suggestedQueries = [
  {
    id: 1,
    text: "What's the total procurement spend for 2025?",
    category: "Spend Analysis",
    icon: "💰"
  },
  {
    id: 2,
    text: "Show me top 10 suppliers by order count",
    category: "Supplier Analysis",
    icon: "🏢"
  },
  {
    id: 3,
    text: "What is the average cost per unit for raw materials?",
    category: "Cost Analysis",
    icon: "📊"
  },
  {
    id: 4,
    text: "Which department has the highest budget utilization?",
    category: "Budget Analysis",
    icon: "📈"
  },
  {
    id: 5,
    text: "List all products purchased in the last quarter",
    category: "Product Analysis",
    icon: "📦"
  }
]

export const getSuggestedQueries = (hasMessages = false) => {
  if (hasMessages) {
    // Return context-aware suggestions based on conversation
    return [
      {
        id: 6,
        text: "Show me more details about this",
        category: "Follow-up",
        icon: "💬"
      },
      {
        id: 7,
        text: "Compare with previous year",
        category: "Comparison",
        icon: "📊"
      }
    ]
  }
  return suggestedQueries
}

