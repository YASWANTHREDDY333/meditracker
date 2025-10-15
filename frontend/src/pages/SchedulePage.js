import React, { useState, useEffect } from 'react';
import { scheduleAPI } from '../api/schedule';
import { toast } from 'sonner';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Calendar as CalendarIcon, Clock, CheckCircle2 } from 'lucide-react';

const SchedulePage = () => {
  const [schedule, setSchedule] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [markingTaken, setMarkingTaken] = useState({});
  const [days, setDays] = useState(7);

  useEffect(() => {
    fetchSchedule();
  }, [days]);

  const fetchSchedule = async () => {
    try {
      setIsLoading(true);
      const data = await scheduleAPI.getUpcoming(days);
      setSchedule(data);
    } catch (error) {
      console.error('Error fetching schedule:', error);
      toast.error('Failed to load schedule');
    } finally {
      setIsLoading(false);
    }
  };

  const handleMarkAsTaken = async (scheduleId) => {
    setMarkingTaken({ ...markingTaken, [scheduleId]: true });
    try {
      await scheduleAPI.markAsTaken(scheduleId);
      toast.success('Medication marked as taken');
      fetchSchedule();
    } catch (error) {
      console.error('Error marking as taken:', error);
      toast.error('Failed to mark medication as taken');
    } finally {
      setMarkingTaken({ ...markingTaken, [scheduleId]: false });
    }
  };

  const groupByDate = (schedules) => {
    const grouped = {};
    schedules.forEach((item) => {
      if (!grouped[item.date]) {
        grouped[item.date] = [];
      }
      grouped[item.date].push(item);
    });
    return grouped;
  };

  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);

    if (date.toDateString() === today.toDateString()) {
      return 'Today';
    } else if (date.toDateString() === tomorrow.toDateString()) {
      return 'Tomorrow';
    } else {
      return date.toLocaleDateString('en-US', {
        weekday: 'long',
        month: 'long',
        day: 'numeric',
      });
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  const groupedSchedule = groupByDate(schedule);
  const sortedDates = Object.keys(groupedSchedule).sort();

  return (
    <div className="p-6 space-y-6" data-testid="schedule-page">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900" data-testid="schedule-title">
            Medication Schedule
          </h1>
          <p className="text-gray-600 mt-1">View your upcoming medication doses</p>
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
            variant={days === 14 ? 'default' : 'outline'}
            onClick={() => setDays(14)}
            size="sm"
          >
            14 Days
          </Button>
          <Button
            variant={days === 30 ? 'default' : 'outline'}
            onClick={() => setDays(30)}
            size="sm"
          >
            30 Days
          </Button>
        </div>
      </div>

      {schedule.length === 0 ? (
        <Card>
          <CardContent className="text-center py-12">
            <CalendarIcon className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No upcoming doses</h3>
            <p className="text-gray-600">Your schedule will appear here once medications are added</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          {sortedDates.map((date) => (
            <Card key={date} data-testid={`schedule-date-${date}`}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CalendarIcon className="h-5 w-5" />
                  {formatDate(date)}
                </CardTitle>
                <CardDescription>{date}</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {groupedSchedule[date]
                    .sort((a, b) => a.time.localeCompare(b.time))
                    .map((item) => (
                      <div
                        key={item.id}
                        className={`flex items-center justify-between p-4 rounded-lg border ${
                          item.status === 'taken'
                            ? 'bg-green-50 border-green-200'
                            : 'bg-white border-gray-200'
                        }`}
                        data-testid={`schedule-item-${item.id}`}
                      >
                        <div className="flex-1">
                          <h4 className="font-semibold text-gray-900">{item.medication_name}</h4>
                          <p className="text-sm text-gray-600">{item.medication_dosage}</p>
                          <p className="text-xs text-gray-500 mt-1">
                            <Clock className="inline h-3 w-3 mr-1" />
                            {item.time}
                          </p>
                        </div>
                        <div>
                          {item.status === 'taken' ? (
                            <div className="flex items-center gap-2 text-green-600">
                              <CheckCircle2 className="h-5 w-5" />
                              <span className="text-sm font-medium">Taken</span>
                            </div>
                          ) : (
                            <Button
                              onClick={() => handleMarkAsTaken(item.id)}
                              disabled={markingTaken[item.id]}
                              size="sm"
                              data-testid={`mark-taken-button-${item.id}`}
                            >
                              {markingTaken[item.id] ? 'Marking...' : 'Mark as Taken'}
                            </Button>
                          )}
                        </div>
                      </div>
                    ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

export default SchedulePage;
