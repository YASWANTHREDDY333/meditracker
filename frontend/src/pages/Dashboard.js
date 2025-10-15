import React, { useState, useEffect } from 'react';
import { scheduleAPI } from '../api/schedule';
import { trackingAPI } from '../api/tracking';
import { toast } from 'sonner';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Pill, Calendar, TrendingUp, CheckCircle2, Clock } from 'lucide-react';

const Dashboard = () => {
  const [todaySchedule, setTodaySchedule] = useState([]);
  const [stats, setStats] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [markingTaken, setMarkingTaken] = useState({});

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setIsLoading(true);
      const [schedule, statsData] = await Promise.all([
        scheduleAPI.getToday(),
        trackingAPI.getStats(7),
      ]);
      setTodaySchedule(schedule);
      setStats(statsData);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setIsLoading(false);
    }
  };

  const handleMarkAsTaken = async (scheduleId) => {
    setMarkingTaken({ ...markingTaken, [scheduleId]: true });
    try {
      await scheduleAPI.markAsTaken(scheduleId);
      toast.success('Medication marked as taken');
      fetchData();
    } catch (error) {
      console.error('Error marking as taken:', error);
      toast.error('Failed to mark medication as taken');
    } finally {
      setMarkingTaken({ ...markingTaken, [scheduleId]: false });
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  const pendingDoses = todaySchedule.filter((s) => s.status === 'pending');
  const takenDoses = todaySchedule.filter((s) => s.status === 'taken');

  return (
    <div className="p-6 space-y-6" data-testid="dashboard">
      <div>
        <h1 className="text-3xl font-bold text-gray-900" data-testid="dashboard-title">Dashboard</h1>
        <p className="text-gray-600 mt-1">Welcome back! Here's your medication overview.</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card data-testid="stat-card-today">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Today's Doses</CardTitle>
            <Calendar className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{todaySchedule.length}</div>
            <p className="text-xs text-gray-600 mt-1">
              {pendingDoses.length} pending, {takenDoses.length} taken
            </p>
          </CardContent>
        </Card>

        <Card data-testid="stat-card-adherence">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Adherence Rate</CardTitle>
            <TrendingUp className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {stats ? `${stats.adherence_rate}%` : '0%'}
            </div>
            <p className="text-xs text-gray-600 mt-1">Last 7 days</p>
          </CardContent>
        </Card>

        <Card data-testid="stat-card-taken">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Doses Taken</CardTitle>
            <CheckCircle2 className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.total_taken || 0}</div>
            <p className="text-xs text-gray-600 mt-1">Last 7 days</p>
          </CardContent>
        </Card>

        <Card data-testid="stat-card-missed">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Missed Doses</CardTitle>
            <Clock className="h-4 w-4 text-red-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.missed_doses || 0}</div>
            <p className="text-xs text-gray-600 mt-1">Last 7 days</p>
          </CardContent>
        </Card>
      </div>

      {/* Today's Schedule */}
      <Card data-testid="todays-schedule-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Pill className="h-5 w-5" />
            Today's Medications
          </CardTitle>
          <CardDescription>
            {todaySchedule.length === 0
              ? 'No medications scheduled for today'
              : `You have ${pendingDoses.length} pending dose${pendingDoses.length !== 1 ? 's' : ''}`}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {todaySchedule.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <p>No medications scheduled for today.</p>
              <p className="text-sm mt-2">Add medications to start tracking.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {todaySchedule.map((schedule) => (
                <div
                  key={schedule.id}
                  className={`flex items-center justify-between p-4 rounded-lg border ${
                    schedule.status === 'taken'
                      ? 'bg-green-50 border-green-200'
                      : 'bg-white border-gray-200'
                  }`}
                  data-testid={`schedule-item-${schedule.id}`}
                >
                  <div className="flex-1">
                    <h4 className="font-semibold text-gray-900">
                      {schedule.medication_name}
                    </h4>
                    <p className="text-sm text-gray-600">{schedule.medication_dosage}</p>
                    <p className="text-xs text-gray-500 mt-1">
                      <Clock className="inline h-3 w-3 mr-1" />
                      {schedule.time}
                    </p>
                  </div>
                  <div>
                    {schedule.status === 'taken' ? (
                      <div className="flex items-center gap-2 text-green-600">
                        <CheckCircle2 className="h-5 w-5" />
                        <span className="text-sm font-medium">Taken</span>
                      </div>
                    ) : (
                      <Button
                        onClick={() => handleMarkAsTaken(schedule.id)}
                        disabled={markingTaken[schedule.id]}
                        size="sm"
                        data-testid={`mark-taken-button-${schedule.id}`}
                      >
                        {markingTaken[schedule.id] ? 'Marking...' : 'Mark as Taken'}
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default Dashboard;
