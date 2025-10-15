import React, { useState, useEffect } from 'react';
import { trackingAPI } from '../api/tracking';
import { toast } from 'sonner';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { History as HistoryIcon, Calendar, Pill } from 'lucide-react';

const HistoryPage = () => {
  const [history, setHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [days, setDays] = useState(30);

  useEffect(() => {
    fetchHistory();
  }, [days]);

  const fetchHistory = async () => {
    try {
      setIsLoading(true);
      const data = await trackingAPI.getHistory(days);
      setHistory(data);
    } catch (error) {
      console.error('Error fetching history:', error);
      toast.error('Failed to load history');
    } finally {
      setIsLoading(false);
    }
  };

  const formatDateTime = (dateStr) => {
    const date = new Date(dateStr);
    return date.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
    });
  };

  const groupByDate = (records) => {
    const grouped = {};
    records.forEach((item) => {
      const date = new Date(item.taken_at).toDateString();
      if (!grouped[date]) {
        grouped[date] = [];
      }
      grouped[date].push(item);
    });
    return grouped;
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  const groupedHistory = groupByDate(history);
  const sortedDates = Object.keys(groupedHistory).sort(
    (a, b) => new Date(b) - new Date(a)
  );

  return (
    <div className="p-6 space-y-6" data-testid="history-page">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900" data-testid="history-title">
            Medication History
          </h1>
          <p className="text-gray-600 mt-1">Track your medication adherence over time</p>
        </div>
        <div className="flex gap-2">
          <Button
            variant={days === 7 ? 'default' : 'outline'}
            onClick={() => setDays(7)}
            size="sm"
          >
            7 Days
          </Button>
          <Button
            variant={days === 30 ? 'default' : 'outline'}
            onClick={() => setDays(30)}
            size="sm"
          >
            30 Days
          </Button>
          <Button
            variant={days === 90 ? 'default' : 'outline'}
            onClick={() => setDays(90)}
            size="sm"
          >
            90 Days
          </Button>
        </div>
      </div>

      {history.length === 0 ? (
        <Card>
          <CardContent className="text-center py-12">
            <HistoryIcon className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No history yet</h3>
            <p className="text-gray-600">
              Start tracking your medications to see your adherence history
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          {sortedDates.map((date) => {
            const dateObj = new Date(date);
            const formattedDate = dateObj.toLocaleDateString('en-US', {
              weekday: 'long',
              month: 'long',
              day: 'numeric',
              year: 'numeric',
            });

            return (
              <Card key={date} data-testid={`history-date-${date}`}>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Calendar className="h-5 w-5" />
                    {formattedDate}
                  </CardTitle>
                  <CardDescription>
                    {groupedHistory[date].length} dose{groupedHistory[date].length !== 1 ? 's' : ''} taken
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {groupedHistory[date]
                      .sort((a, b) => new Date(b.taken_at) - new Date(a.taken_at))
                      .map((item) => (
                        <div
                          key={item.id}
                          className="flex items-center justify-between p-4 rounded-lg border bg-green-50 border-green-200"
                          data-testid={`history-item-${item.id}`}
                        >
                          <div className="flex items-center gap-3">
                            <div className="bg-green-100 p-2 rounded-lg">
                              <Pill className="h-5 w-5 text-green-600" />
                            </div>
                            <div>
                              <h4 className="font-semibold text-gray-900">
                                {item.medication_name}
                              </h4>
                              <p className="text-sm text-gray-600">{item.medication_dosage}</p>
                            </div>
                          </div>
                          <div className="text-right">
                            <p className="text-sm font-medium text-gray-900">
                              {formatDateTime(item.taken_at)}
                            </p>
                          </div>
                        </div>
                      ))}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default HistoryPage;
