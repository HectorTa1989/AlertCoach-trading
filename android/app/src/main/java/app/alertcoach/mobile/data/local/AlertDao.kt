package app.alertcoach.mobile.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import app.alertcoach.mobile.data.model.CachedAlert
import kotlinx.coroutines.flow.Flow

@Dao
interface AlertDao {
    @Query("SELECT * FROM alerts ORDER BY armedAt DESC")
    fun observeAll(): Flow<List<CachedAlert>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertAll(alerts: List<CachedAlert>)

    @Query("DELETE FROM alerts WHERE id NOT IN (:ids)")
    suspend fun deleteMissing(ids: List<String>)

    @Query("DELETE FROM alerts")
    suspend fun clear()
}

