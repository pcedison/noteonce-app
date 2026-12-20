package invalid.noteonce.lab.r110
import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.widget.RemoteViews
class OpenTodayProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) {
        val target = Intent(Intent.ACTION_VIEW, Uri.parse("noteonce-r110://today"), context, MainActivity::class.java)
        val action = PendingIntent.getActivity(context,105,target,PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        for (id in ids) {
            val views = RemoteViews(context.packageName, R.layout.noteonce_today)
            views.setOnClickPendingIntent(R.id.today_action,action)
            manager.updateAppWidget(id,views)
        }
    }
}
