package app.alertcoach.mobile.ui

import androidx.lifecycle.ViewModel
import app.alertcoach.mobile.data.SessionStore
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject

@HiltViewModel
class RootViewModel @Inject constructor(val sessionStore: SessionStore) : ViewModel()

