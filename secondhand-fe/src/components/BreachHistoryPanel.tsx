import React, { useEffect, useState } from "react";
import { api } from "../api";

interface Breach {
  breach_type: "buyer_timeout" | "seller_timeout";
  stage: string;
  description: string;
  occurred_at: string | null;
  negotiation_id?: number;
}

interface BreachHistoryData {
  total_breaches: number;
  buyer_breaches: number;
  seller_breaches: number;
  breaches: Breach[];
}

interface BreachHistoryPanelProps {
  userId?: number; // If provided, shows public view for that user. Otherwise shows current user's history
  showNegotiationId?: boolean; // Whether to show negotiation IDs (only for own history)
}

export default function BreachHistoryPanel({ userId, showNegotiationId = false }: BreachHistoryPanelProps) {
  const [data, setData] = useState<BreachHistoryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchBreachHistory();
  }, [userId]);

  async function fetchBreachHistory() {
    try {
      setLoading(true);
      setError(null);
      const result = userId
        ? await api.getUserBreachHistory(userId)
        : await api.getMyBreachHistory();
      setData(result);
    } catch (err: any) {
      setError(err?.message || "Failed to load breach history");
    } finally {
      setLoading(false);
    }
  }

  const formatDate = (dateString: string | null) => {
    if (!dateString) return "Unknown";
    return new Date(dateString).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const getBreachIcon = (type: string) => {
    if (type === "buyer_timeout") {
      return (
        <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
          <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
        </svg>
      );
    }
    return (
      <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
        <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
      </svg>
    );
  };

  if (loading) {
    return (
      <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-white/50 shadow-lg">
        <div className="flex items-center justify-center py-12">
          <svg className="animate-spin h-8 w-8 text-red-600" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-white/50 shadow-lg">
        <div className="bg-gradient-to-r from-red-50 to-pink-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl flex items-start">
          <svg className="w-5 h-5 mr-2 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
          </svg>
          <span className="text-sm">{error}</span>
        </div>
      </div>
    );
  }

  if (!data) return null;

  return (
    <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-white/50 shadow-lg">
      {/* Header */}
      <div className="flex items-center mb-6">
        <div className="inline-flex items-center justify-center w-12 h-12 bg-gradient-to-br from-red-500 to-pink-600 rounded-xl shadow-lg mr-4">
          <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <div>
          <h3 className="text-2xl font-bold bg-gradient-to-r from-red-600 to-pink-600 bg-clip-text text-transparent">
            Breach History
          </h3>
          <p className="text-gray-600 text-sm">Negotiation timeouts and violations</p>
        </div>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div className="bg-gradient-to-br from-red-50 to-pink-50 rounded-xl p-4 border border-red-100">
          <p className="text-sm text-gray-600 mb-1">Total Breaches</p>
          <p className="text-3xl font-bold text-red-600">{data.total_breaches}</p>
        </div>
        <div className="bg-gradient-to-br from-orange-50 to-amber-50 rounded-xl p-4 border border-orange-100">
          <p className="text-sm text-gray-600 mb-1">As Buyer</p>
          <p className="text-3xl font-bold text-orange-600">{data.buyer_breaches}</p>
        </div>
        <div className="bg-gradient-to-br from-purple-50 to-pink-50 rounded-xl p-4 border border-purple-100">
          <p className="text-sm text-gray-600 mb-1">As Seller</p>
          <p className="text-3xl font-bold text-purple-600">{data.seller_breaches}</p>
        </div>
      </div>

      {/* Breach List */}
      {data.breaches.length === 0 ? (
        <div className="text-center py-12">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-green-100 to-emerald-100 rounded-full mb-4">
            <svg className="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-gray-700 mb-2">Clean Record!</h3>
          <p className="text-gray-500">No negotiation breaches found</p>
        </div>
      ) : (
        <div className="space-y-3">
          <h4 className="text-sm font-semibold text-gray-700 mb-2">Breach Records</h4>
          {data.breaches.map((breach, index) => (
            <div
              key={index}
              className={`p-4 rounded-xl border transition-all ${
                breach.breach_type === "buyer_timeout"
                  ? "bg-gradient-to-r from-orange-50 to-amber-50 border-orange-200"
                  : "bg-gradient-to-r from-purple-50 to-pink-50 border-purple-200"
              }`}
            >
              <div className="flex items-start">
                <div
                  className={`flex-shrink-0 w-10 h-10 rounded-lg flex items-center justify-center mr-3 ${
                    breach.breach_type === "buyer_timeout"
                      ? "bg-orange-100 text-orange-600"
                      : "bg-purple-100 text-purple-600"
                  }`}
                >
                  {getBreachIcon(breach.breach_type)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between mb-1">
                    <span
                      className={`inline-block px-2 py-1 rounded-md text-xs font-semibold ${
                        breach.breach_type === "buyer_timeout"
                          ? "bg-orange-100 text-orange-700"
                          : "bg-purple-100 text-purple-700"
                      }`}
                    >
                      {breach.breach_type === "buyer_timeout" ? "Buyer Timeout" : "Seller Timeout"}
                    </span>
                    <span className="text-xs text-gray-500">{formatDate(breach.occurred_at)}</span>
                  </div>
                  <p className="text-sm text-gray-700 font-medium mb-1">{breach.description}</p>
                  <p className="text-xs text-gray-500">
                    Stage: <span className="font-medium">{breach.stage.replace(/_/g, " ")}</span>
                    {showNegotiationId && breach.negotiation_id && (
                      <span className="ml-2">• Negotiation #{breach.negotiation_id}</span>
                    )}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Info Note */}
      {data.total_breaches > 0 && (
        <div className="mt-6 bg-gradient-to-r from-blue-50 to-cyan-50 border border-blue-200 rounded-xl p-4">
          <div className="flex items-start">
            <svg className="w-5 h-5 text-blue-600 mr-2 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
            </svg>
            <div className="text-sm text-blue-700">
              <p className="font-semibold mb-1">Privacy Notice</p>
              <p>Item details are not shown in breach history to protect user privacy. Only breach type, stage, and timestamp are recorded.</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
