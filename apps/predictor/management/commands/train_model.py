from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from django.core.management.base import BaseCommand
from sklearn.metrics import mean_absolute_error, mean_squared_error
from xgboost import XGBRegressor

_COLS_CAT = ['CARACTER', 'ORIGEN', 'DEPARTAMENTO', 'MUNICIPIO']
_BASE = Path('ml_project/entrenamiento_csv')
_OUTPUT = Path('ml_models/modelo_xgb.pkl')


class Command(BaseCommand):
    help = 'Entrena el modelo XGBoost y guarda el artefacto en ml_models/modelo_xgb.pkl'

    def handle(self, *args, **options):
        self.stdout.write('Cargando datasets...')

        x_train = pd.read_csv(_BASE / 'X_train.csv')
        y_train = pd.read_csv(_BASE / 'y_train.csv')
        x_val = pd.read_csv(_BASE / 'X_val.csv')
        y_val = pd.read_csv(_BASE / 'y_val.csv')
        x_test = pd.read_csv(_BASE / 'X_test.csv')
        y_test = pd.read_csv(_BASE / 'y_test.csv')

        self.stdout.write(f'  Train: {x_train.shape} | Val: {x_val.shape} | Test: {x_test.shape}')

        for col in _COLS_CAT:
            x_train[col] = x_train[col].astype('category')
            x_val[col] = x_val[col].astype('category').cat.set_categories(x_train[col].cat.categories)
            x_test[col] = x_test[col].astype('category').cat.set_categories(x_train[col].cat.categories)

        cat_categories = {col: x_train[col].cat.categories.tolist() for col in _COLS_CAT}

        self.stdout.write('Entrenando XGBoost...')
        model = XGBRegressor(
            objective='reg:squarederror',
            eval_metric='rmse',
            random_state=42,
            n_estimators=500,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            enable_categorical=True,
            early_stopping_rounds=50,
        )
        model.fit(x_train, y_train, eval_set=[(x_val, y_val)], verbose=False)

        y_pred = np.clip(model.predict(x_test), 0, 100)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        self.stdout.write(f'  RMSE: {rmse:.2f} | MAE: {mae:.2f}')

        _OUTPUT.parent.mkdir(exist_ok=True)
        joblib.dump({'model': model, 'cat_categories': cat_categories}, _OUTPUT)
        self.stdout.write(self.style.SUCCESS(f'Modelo guardado en {_OUTPUT}'))
