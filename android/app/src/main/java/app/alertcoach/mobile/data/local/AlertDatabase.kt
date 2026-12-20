package app.alertcoach.mobile.data.local

import androidx.room.Database
import androidx.room.RoomDatabase
import app.alertcoach.mobile.data.model.CachedAlert

@Database(entities = [CachedAlert::class], version = 1, exportSchema = true)
abstract class AlertDatabase : RoomDatabase() {
    abstract fun alertDao(): AlertDao
}

