#!/usr/bin/env python3
"""
================================================================================
 通用数学建模框架 (General Mathematical Modeling Framework)
================================================================================
 订单: 数学建模: 都行 (order_id: 20260523214638)
 描述: 覆盖优化、预测、分类、聚类等常见数学建模问题的Python工具库。
       支持快速原型构建、模型训练、评估与可视化。

 模块一览:
   1. DataPreprocessor  - 数据预处理 (归一化/标准化/缺失值/特征工程)
   2. OptimizationModel - 优化模型 (线性规划 / 非线性 / 整数规划)
   3. RegressionModel   - 回归预测 (线性/多项式/Ridge/Lasso/时间序列)
   4. ClassificationModel - 分类模型 (Logistic/SVM/决策树/随机森林/KNN)
   5. ClusteringModel   - 聚类模型 (K-Means/层次聚类/DBSCAN/GMM)
   6. ModelEvaluator    - 模型评估 (MSE/RMSE/MAE/R²/混淆矩阵/交叉验证)
   7. Visualizer        - 可视化 (拟合图/残差图/决策边界/聚类散点图)
   8. ModelSelector     - 模型选择 (GridSearch / CrossValidation)

 依赖: numpy, scipy, scikit-learn, matplotlib, pandas
 安装: pip install numpy scipy scikit-learn matplotlib pandas
================================================================================
"""

import warnings
import itertools
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # 无头环境兼容
import matplotlib.pyplot as plt

from scipy.optimize import linprog, minimize, Bounds, LinearConstraint, NonlinearConstraint
from scipy import stats
from scipy.cluster.hierarchy import dendrogram, linkage

from sklearn.preprocessing import StandardScaler, MinMaxScaler, PolynomialFeatures
from sklearn.impute import SimpleImputer
from sklearn.model_selection import (
    train_test_split, cross_val_score, GridSearchCV, KFold, StratifiedKFold
)
from sklearn.linear_model import (
    LinearRegression, Ridge, Lasso, LogisticRegression, SGDRegressor
)
from sklearn.svm import SVC, SVR
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.metrics import (
    mean_squared_error, mean_absolute_error, r2_score,
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, silhouette_score
)
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer

warnings.filterwarnings('ignore')

# ============================================================================
#  1. 数据预处理器
# ============================================================================

class DataPreprocessor:
    """数据预处理工具：归一化、标准化、缺失值处理、多项式特征。"""

    def __init__(self):
        self.scaler: Optional[StandardScaler | MinMaxScaler] = None
        self.imputer: Optional[SimpleImputer] = None
        self.poly: Optional[PolynomialFeatures] = None

    def normalize(self, X: np.ndarray, method: str = 'minmax') -> np.ndarray:
        """
        数据归一化/标准化。

        Args:
            X: 输入数据, shape (n_samples, n_features)
            method: 'minmax' (Min-Max归一化) 或 'zscore' (Z-score标准化)

        Returns:
            变换后的数据
        """
        if method == 'minmax':
            self.scaler = MinMaxScaler()
        elif method == 'zscore':
            self.scaler = StandardScaler()
        else:
            raise ValueError(f"未知归一化方法: {method}")
        return self.scaler.fit_transform(X)

    def fill_missing(self, X: np.ndarray, strategy: str = 'mean') -> np.ndarray:
        """
        缺失值填充。

        Args:
            X: 含 NaN 的数据
            strategy: 'mean', 'median', 'most_frequent', 'constant'

        Returns:
            填充后的数据
        """
        self.imputer = SimpleImputer(strategy=strategy)
        return self.imputer.fit_transform(X)

    def polynomial_features(self, X: np.ndarray, degree: int = 2,
                            include_bias: bool = False) -> np.ndarray:
        """生成多项式特征。"""
        self.poly = PolynomialFeatures(degree=degree, include_bias=include_bias)
        return self.poly.fit_transform(X)

    @staticmethod
    def train_test_split(X: np.ndarray, y: np.ndarray,
                         test_size: float = 0.2,
                         random_state: int = 42) -> Tuple[np.ndarray, ...]:
        """划分训练集和测试集。"""
        return train_test_split(X, y, test_size=test_size, random_state=random_state)


# ============================================================================
#  2. 优化模型
# ============================================================================

class OptimizationModel:
    """
    优化模型求解器。

    支持:
      - 线性规划 (Linear Programming)
      - 非线性规划 (Nonlinear Programming)
      - 整数规划 (近似，通过分支定界或约束)

    示例:
        model = OptimizationModel()
        result = model.linear_program(
            c=[-1, -2],      # 目标系数 (最大化: 取负)
            A_ub=[[2, 1], [1, 1]],  # 不等式约束矩阵
            b_ub=[20, 16],           # 不等式约束右端
            bounds=[(0, None), (0, None)]  # 变量边界
        )
        print(result)
    """

    @staticmethod
    def linear_program(
        c: list,
        A_ub: Optional[list] = None,
        b_ub: Optional[list] = None,
        A_eq: Optional[list] = None,
        b_eq: Optional[list] = None,
        bounds: Optional[list] = None,
        maximize: bool = False
    ) -> Dict[str, Any]:
        """
        线性规划求解 (使用 scipy.optimize.linprog, 默认 HiGHS 方法)。

        Args:
            c: 目标函数系数 (默认最小化; maximize=True 则最大化)
            A_ub: 不等式约束系数矩阵 (A_ub @ x <= b_ub)
            b_ub: 不等式约束右端向量
            A_eq: 等式约束系数矩阵 (A_eq @ x == b_eq)
            b_eq: 等式约束右端向量
            bounds: 变量边界 [(low, high), ...]
            maximize: True=最大化, False=最小化

        Returns:
            dict: {'success', 'x', 'fun', 'message', 'nit'}
        """
        c_arr = np.array(c, dtype=float)
        if maximize:
            c_arr = -c_arr  # 最大化转为最小化负目标

        result = linprog(
            c=c_arr,
            A_ub=np.array(A_ub) if A_ub is not None else None,
            b_ub=np.array(b_ub) if b_ub is not None else None,
            A_eq=np.array(A_eq) if A_eq is not None else None,
            b_eq=np.array(b_eq) if b_eq is not None else None,
            bounds=bounds,
            method='highs'
        )

        opt_val = -result.fun if maximize and result.success else result.fun

        return {
            'success': result.success,
            'x': result.x.tolist() if result.success else None,
            'fun': opt_val,
            'message': result.message,
            'nit': result.nit
        }

    @staticmethod
    def nonlinear_program(
        func: callable,
        x0: list,
        bounds: Optional[list] = None,
        constraints: Optional[list] = None,
        method: str = 'SLSQP'
    ) -> Dict[str, Any]:
        """
        非线性规划求解。

        Args:
            func: 目标函数 f(x) -> float
            x0: 初始猜测值
            bounds: 变量边界 [(low, high), ...]
            constraints: scipy.optimize 约束列表
            method: 'SLSQP', 'trust-constr', 'Nelder-Mead'

        Returns:
            dict: {'success', 'x', 'fun', 'message', 'nit', 'nfev'}
        """
        result = minimize(
            fun=func,
            x0=np.array(x0, dtype=float),
            method=method,
            bounds=bounds,
            constraints=constraints
        )

        return {
            'success': result.success,
            'x': result.x.tolist() if result.success else None,
            'fun': result.fun,
            'message': result.message,
            'nit': getattr(result, 'nit', 0),
            'nfev': getattr(result, 'nfev', 0)
        }

    @staticmethod
    def integer_program_brute(
        c: list,
        A_ub: list,
        b_ub: list,
        var_ranges: List[Tuple[int, int]],
        maximize: bool = False
    ) -> Dict[str, Any]:
        """
        整数规划 (小规模暴力枚举求解)。

        Args:
            c: 目标系数
            A_ub: 不等式约束矩阵
            b_ub: 不等式约束右端
            var_ranges: 每个变量的整数范围 [(min, max), ...]
            maximize: 是否最大化

        Returns:
            dict: {'success', 'x', 'fun'}
        """
        c_arr = np.array(c, dtype=float)
        A = np.array(A_ub, dtype=float)
        b = np.array(b_ub, dtype=float)

        best_x = None
        best_val = -np.inf if maximize else np.inf

        ranges = [range(low, high + 1) for low, high in var_ranges]

        for x_candidate in itertools.product(*ranges):
            x_arr = np.array(x_candidate, dtype=float)
            if np.all(A @ x_arr <= b):
                val = np.dot(c_arr, x_arr)
                if maximize:
                    if val > best_val:
                        best_val = val
                        best_x = x_arr
                else:
                    if val < best_val:
                        best_val = val
                        best_x = x_arr

        return {
            'success': best_x is not None,
            'x': best_x.tolist() if best_x is not None else None,
            'fun': best_val
        }


# ============================================================================
#  3. 回归模型
# ============================================================================

class RegressionModel:
    """
    回归预测模型集合。

    模型:
      - LinearRegression  (线性回归)
      - Ridge / Lasso     (岭回归 / LASSO)
      - Polynomial        (多项式回归)
      - SVR               (支持向量回归)
      - RandomForestRegressor (随机森林回归)

    用法:
        model = RegressionModel()
        model.fit(X_train, y_train, model_type='ridge', alpha=1.0)
        y_pred = model.predict(X_test)
    """

    _MODELS = {
        'linear': LinearRegression,
        'ridge': Ridge,
        'lasso': Lasso,
        'svr': SVR,
        'rf': RandomForestRegressor,
        'tree': DecisionTreeRegressor,
    }

    def __init__(self):
        self.model: Optional[Any] = None
        self.model_type: str = ''
        self.poly: Optional[PolynomialFeatures] = None
        self._is_poly: bool = False
        self.params: Dict[str, Any] = {}

    def fit(self, X: np.ndarray, y: np.ndarray,
            model_type: str = 'linear',
            poly_degree: Optional[int] = None,
            **kwargs) -> 'RegressionModel':
        """
        训练回归模型。

        Args:
            X: 特征矩阵
            y: 目标值
            model_type: 'linear', 'ridge', 'lasso', 'svr', 'rf', 'tree'
            poly_degree: 多项式次数 (None 则不生成多项式特征)
            **kwargs: 传给模型构造函数的参数 (如 alpha, C, n_estimators)

        Returns:
            self
        """
        self.model_type = model_type
        self.params = kwargs

        if model_type not in self._MODELS:
            raise ValueError(f"未知回归模型: {model_type}. 可选: {list(self._MODELS.keys())}")

        if poly_degree is not None and poly_degree > 1:
            self.poly = PolynomialFeatures(degree=poly_degree, include_bias=False)
            X = self.poly.fit_transform(X)
            self._is_poly = True
        else:
            self._is_poly = False

        model_cls = self._MODELS[model_type]
        self.model = model_cls(**kwargs)
        self.model.fit(X, y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """预测。"""
        if self.model is None:
            raise RuntimeError("模型尚未训练，请先调用 fit()")
        if self._is_poly and self.poly is not None:
            X = self.poly.transform(X)
        return self.model.predict(X)

    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """返回 R² 分数。"""
        y_pred = self.predict(X)
        return r2_score(y, y_pred)


# ============================================================================
#  4. 分类模型
# ============================================================================

class ClassificationModel:
    """
    分类模型集合。

    模型:
      - LogisticRegression  (逻辑回归)
      - SVC                 (支持向量机分类)
      - DecisionTree        (决策树)
      - RandomForest        (随机森林)
      - KNN                 (K近邻)

    用法:
        model = ClassificationModel()
        model.fit(X_train, y_train, model_type='rf', n_estimators=100)
        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)
    """

    _MODELS = {
        'logistic': LogisticRegression,
        'svm': SVC,
        'tree': DecisionTreeClassifier,
        'rf': RandomForestClassifier,
        'knn': KNeighborsClassifier,
    }

    def __init__(self):
        self.model: Optional[Any] = None
        self.model_type: str = ''

    def fit(self, X: np.ndarray, y: np.ndarray,
            model_type: str = 'rf',
            **kwargs) -> 'ClassificationModel':
        """
        训练分类模型。

        Args:
            X: 特征矩阵
            y: 标签 (0, 1, ...)
            model_type: 'logistic', 'svm', 'tree', 'rf', 'knn'
            **kwargs: 模型参数

        Returns:
            self
        """
        if model_type not in self._MODELS:
            raise ValueError(f"未知分类模型: {model_type}. 可选: {list(self._MODELS.keys())}")

        self.model_type = model_type
        model_cls = self._MODELS[model_type]

        # SVC 默认启用概率估计
        if model_type == 'svm' and 'probability' not in kwargs:
            kwargs['probability'] = True
        # Logistic 默认增加迭代次数
        if model_type == 'logistic' and 'max_iter' not in kwargs:
            kwargs['max_iter'] = 1000

        self.model = model_cls(**kwargs)
        self.model.fit(X, y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """预测类别。"""
        if self.model is None:
            raise RuntimeError("模型尚未训练")
        return self.model.predict(X)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """预测概率。"""
        if self.model is None:
            raise RuntimeError("模型尚未训练")
        if not hasattr(self.model, 'predict_proba'):
            raise RuntimeError(f"{self.model_type} 不支持概率预测")
        return self.model.predict_proba(X)

    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """返回准确率。"""
        return accuracy_score(y, self.predict(X))


# ============================================================================
#  5. 聚类模型
# ============================================================================

class ClusteringModel:
    """
    聚类模型集合。

    模型:
      - KMeans         (K均值聚类)
      - Agglomerative  (层次聚类)
      - DBSCAN         (密度聚类)
      - GMM            (高斯混合模型)

    用法:
        model = ClusteringModel()
        labels = model.fit_predict(X, model_type='kmeans', n_clusters=3)
        score = model.silhouette(X, labels)
    """

    def __init__(self):
        self.model: Optional[Any] = None
        self.model_type: str = ''
        self.labels_: Optional[np.ndarray] = None

    def fit_predict(self, X: np.ndarray,
                    model_type: str = 'kmeans',
                    **kwargs) -> np.ndarray:
        """
        执行聚类并返回标签。

        Args:
            X: 特征矩阵
            model_type: 'kmeans', 'agglomerative', 'dbscan', 'gmm'
            **kwargs: 模型参数 (n_clusters, eps, min_samples 等)

        Returns:
            labels: 聚类标签数组
        """
        self.model_type = model_type

        if model_type == 'kmeans':
            n_clusters = kwargs.pop('n_clusters', 3)
            self.model = KMeans(n_clusters=n_clusters, random_state=42, n_init='auto', **kwargs)
            self.labels_ = self.model.fit_predict(X)

        elif model_type == 'agglomerative':
            n_clusters = kwargs.pop('n_clusters', 3)
            self.model = AgglomerativeClustering(n_clusters=n_clusters, **kwargs)
            self.labels_ = self.model.fit_predict(X)

        elif model_type == 'dbscan':
            eps = kwargs.pop('eps', 0.5)
            min_samples = kwargs.pop('min_samples', 5)
            self.model = DBSCAN(eps=eps, min_samples=min_samples, **kwargs)
            self.labels_ = self.model.fit_predict(X)

        elif model_type == 'gmm':
            n_components = kwargs.pop('n_components', 3)
            self.model = GaussianMixture(n_components=n_components, random_state=42, **kwargs)
            self.labels_ = self.model.fit_predict(X)

        else:
            raise ValueError(f"未知聚类模型: {model_type}. 可选: kmeans, agglomerative, dbscan, gmm")

        return self.labels_

    def get_centroids(self) -> Optional[np.ndarray]:
        """获取聚类中心 (仅 KMeans / GMM)。"""
        if self.model is None:
            return None
        if isinstance(self.model, KMeans):
            return self.model.cluster_centers_
        if isinstance(self.model, GaussianMixture):
            return self.model.means_
        return None

    @staticmethod
    def silhouette(X: np.ndarray, labels: np.ndarray) -> float:
        """计算轮廓系数 (Silhouette Score)。"""
        unique = set(labels)
        if -1 in unique:
            unique.discard(-1)
        if len(unique) < 2:
            return float('nan')
        return silhouette_score(X, labels)


# ============================================================================
#  6. 模型评估器
# ============================================================================

class ModelEvaluator:
    """模型评估工具集合。"""

    @staticmethod
    def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        """
        回归评估指标。

        Returns:
            dict: {'MSE', 'RMSE', 'MAE', 'R2', 'MAPE', 'ExplainedVar'}
        """
        mse = mean_squared_error(y_true, y_pred)
        mae = mean_absolute_error(y_true, y_pred)
        r2 = r2_score(y_true, y_pred)
        # MAPE
        mask = y_true != 0
        mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100 if mask.any() else np.nan
        # Explained Variance
        ev = 1 - np.var(y_true - y_pred) / np.var(y_true) if np.var(y_true) > 0 else 1.0

        return {
            'MSE': round(mse, 6),
            'RMSE': round(np.sqrt(mse), 6),
            'MAE': round(mae, 6),
            'R2': round(r2, 6),
            'MAPE(%)': round(mape, 4),
            'ExplainedVar': round(ev, 6)
        }

    @staticmethod
    def classification_metrics(y_true: np.ndarray, y_pred: np.ndarray,
                               average: str = 'weighted') -> Dict[str, Any]:
        """
        分类评估指标。

        Returns:
            dict: {'Accuracy', 'Precision', 'Recall', 'F1', 'ConfusionMatrix'}
        """
        return {
            'Accuracy': round(accuracy_score(y_true, y_pred), 6),
            'Precision': round(precision_score(y_true, y_pred, average=average, zero_division=0), 6),
            'Recall': round(recall_score(y_true, y_pred, average=average, zero_division=0), 6),
            'F1': round(f1_score(y_true, y_pred, average=average, zero_division=0), 6),
            'ConfusionMatrix': confusion_matrix(y_true, y_pred).tolist()
        }

    @staticmethod
    def cross_validation(model, X: np.ndarray, y: np.ndarray,
                         cv: int = 5, scoring: str = 'accuracy',
                         task: str = 'classification') -> Dict[str, float]:
        """
        交叉验证。

        Args:
            model: sklearn 模型实例
            X, y: 数据
            cv: 折数
            scoring: 评分方式
            task: 'classification' 或 'regression'

        Returns:
            {'Mean': ..., 'Std': ..., 'Scores': [...]}
        """
        if task == 'classification':
            kf = StratifiedKFold(n_splits=cv, shuffle=True, random_state=42)
        else:
            kf = KFold(n_splits=cv, shuffle=True, random_state=42)

        scores = cross_val_score(model, X, y, cv=kf, scoring=scoring)
        return {
            'Mean': round(float(np.mean(scores)), 6),
            'Std': round(float(np.std(scores)), 6),
            'Scores': [round(float(s), 6) for s in scores]
        }

    @staticmethod
    def grid_search(model, param_grid: dict, X: np.ndarray, y: np.ndarray,
                    cv: int = 5, scoring: str = 'accuracy') -> Dict[str, Any]:
        """
        网格搜索超参数调优。

        Returns:
            {'best_params', 'best_score', 'best_model'}
        """
        gs = GridSearchCV(model, param_grid, cv=cv, scoring=scoring, n_jobs=-1)
        gs.fit(X, y)
        return {
            'best_params': gs.best_params_,
            'best_score': round(float(gs.best_score_), 6),
            'best_model': gs.best_estimator_
        }


# ============================================================================
#  7. 可视化工具
# ============================================================================

class Visualizer:
    """结果可视化。"""

    def __init__(self, figsize: Tuple[int, int] = (10, 6), dpi: int = 100):
        self.figsize = figsize
        self.dpi = dpi

    def regression_plot(self, y_true: np.ndarray, y_pred: np.ndarray,
                        title: str = 'Regression: True vs Predicted',
                        save_path: Optional[str] = None) -> plt.Figure:
        """回归拟合图：真实值 vs 预测值 + 残差分布。"""
        fig, axes = plt.subplots(1, 2, figsize=self.figsize, dpi=self.dpi)

        # 左: 真实 vs 预测
        ax = axes[0]
        ax.scatter(y_true, y_pred, alpha=0.6, edgecolors='k', linewidth=0.5)
        lims = [min(y_true.min(), y_pred.min()), max(y_true.max(), y_pred.max())]
        ax.plot(lims, lims, 'r--', linewidth=2, label='Ideal fit')
        ax.set_xlabel('True Values')
        ax.set_ylabel('Predicted Values')
        ax.set_title(f'{title} - Fit')
        ax.legend()
        ax.grid(True, alpha=0.3)

        # 右: 残差
        ax = axes[1]
        residuals = y_true - y_pred
        ax.scatter(y_pred, residuals, alpha=0.6, edgecolors='k', linewidth=0.5)
        ax.axhline(y=0, color='r', linestyle='--', linewidth=2)
        ax.set_xlabel('Predicted Values')
        ax.set_ylabel('Residuals')
        ax.set_title(f'{title} - Residuals')
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        return fig

    def classification_confusion(self, y_true: np.ndarray, y_pred: np.ndarray,
                                  class_names: Optional[list] = None,
                                  title: str = 'Confusion Matrix',
                                  save_path: Optional[str] = None) -> plt.Figure:
        """分类混淆矩阵热力图。"""
        from sklearn.metrics import ConfusionMatrixDisplay
        cm = confusion_matrix(y_true, y_pred)
        fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)
        disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=class_names)
        disp.plot(ax=ax, cmap='Blues', values_format='d')
        ax.set_title(title)
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        return fig

    def cluster_scatter(self, X: np.ndarray, labels: np.ndarray,
                        centroids: Optional[np.ndarray] = None,
                        title: str = 'Clustering Results',
                        save_path: Optional[str] = None) -> plt.Figure:
        """聚类散点图 (仅展示前2维)。"""
        fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)

        unique_labels = set(labels)
        cmap = plt.cm.get_cmap('tab10', len(unique_labels))

        for lbl in sorted(unique_labels):
            mask = labels == lbl
            label_name = f'Noise ({lbl})' if lbl == -1 else f'Cluster {lbl}'
            ax.scatter(X[mask, 0], X[mask, 1], label=label_name,
                       alpha=0.7, edgecolors='k', linewidth=0.5)

        if centroids is not None:
            ax.scatter(centroids[:, 0], centroids[:, 1],
                       marker='X', s=200, c='red', edgecolors='k',
                       linewidth=1.5, label='Centroids', zorder=5)

        ax.set_xlabel('Feature 1')
        ax.set_ylabel('Feature 2')
        ax.set_title(title)
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        return fig

    def optimization_convergence(self, history: list,
                                  title: str = 'Optimization Convergence',
                                  save_path: Optional[str] = None) -> plt.Figure:
        """优化收敛曲线。"""
        fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)
        ax.plot(history, marker='o', linewidth=2, markersize=4)
        ax.set_xlabel('Iteration')
        ax.set_ylabel('Objective Value')
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        return fig

    def close_all(self):
        """关闭所有图表。"""
        plt.close('all')


# ============================================================================
#  8. 模型选择器 (高层接口)
# ============================================================================

class ModelSelector:
    """
    自动模型选择——在一组候选模型上做交叉验证，返回最佳模型。

    用法:
        selector = ModelSelector()
        best = selector.select_regressor(X, y)
        # best = selector.select_classifier(X, y)
    """

    def select_regressor(self, X: np.ndarray, y: np.ndarray,
                         candidates: Optional[List[Tuple[str, Any]]] = None,
                         cv: int = 5, scoring: str = 'neg_mean_squared_error') -> Dict[str, Any]:
        """
        在一组回归模型中自动选最优。

        Returns:
            {'best_model_name', 'best_score', 'best_model', 'all_results'}
        """
        if candidates is None:
            candidates = [
                ('linear', LinearRegression()),
                ('ridge', Ridge(alpha=1.0)),
                ('lasso', Lasso(alpha=0.1)),
                ('rf', RandomForestRegressor(n_estimators=100, random_state=42)),
            ]

        best_name, best_score, best_model = None, -np.inf, None
        all_results = {}

        for name, model in candidates:
            scores = cross_val_score(model, X, y, cv=cv, scoring=scoring)
            mean_score = float(np.mean(scores))
            all_results[name] = {'mean': round(mean_score, 6), 'std': round(float(np.std(scores)), 6)}
            if mean_score > best_score:
                best_score = mean_score
                best_name = name
                best_model = model

        # 用全部数据重新训练最佳模型
        if best_model is not None:
            best_model.fit(X, y)

        return {
            'best_model_name': best_name,
            'best_score': round(best_score, 6),
            'best_model': best_model,
            'all_results': all_results
        }

    def select_classifier(self, X: np.ndarray, y: np.ndarray,
                          candidates: Optional[List[Tuple[str, Any]]] = None,
                          cv: int = 5, scoring: str = 'accuracy') -> Dict[str, Any]:
        """
        在一组分类模型中自动选最优。
        """
        if candidates is None:
            candidates = [
                ('logistic', LogisticRegression(max_iter=1000)),
                ('svm', SVC(probability=True)),
                ('rf', RandomForestClassifier(n_estimators=100, random_state=42)),
                ('knn', KNeighborsClassifier(n_neighbors=5)),
                ('tree', DecisionTreeClassifier(random_state=42)),
            ]

        best_name, best_score, best_model = None, -np.inf, None
        all_results = {}

        for name, model in candidates:
            scores = cross_val_score(model, X, y, cv=cv, scoring=scoring)
            mean_score = float(np.mean(scores))
            all_results[name] = {'mean': round(mean_score, 6), 'std': round(float(np.std(scores)), 6)}
            if mean_score > best_score:
                best_score = mean_score
                best_name = name
                best_model = model

        if best_model is not None:
            best_model.fit(X, y)

        return {
            'best_model_name': best_name,
            'best_score': round(best_score, 6),
            'best_model': best_model,
            'all_results': all_results
        }


# ============================================================================
#  数据生成器 (演示用)
# ============================================================================

class DataGenerator:
    """合成数据生成器，用于演示和测试。"""

    @staticmethod
    def regression_data(n_samples: int = 200, noise: float = 0.5,
                        random_state: int = 42) -> Tuple[np.ndarray, np.ndarray]:
        """
        生成回归演示数据。
        y = 3*x1 + 2*x2^2 + sin(x3) + noise
        """
        rng = np.random.RandomState(random_state)
        X = rng.rand(n_samples, 3) * 5
        y = (3 * X[:, 0] + 2 * X[:, 1]**2 + np.sin(X[:, 2]) * 2
             + rng.randn(n_samples) * noise)
        return X, y

    @staticmethod
    def classification_data(n_samples: int = 300, n_classes: int = 3,
                            random_state: int = 42) -> Tuple[np.ndarray, np.ndarray]:
        """生成分类演示数据 (使用 sklearn 的 make_classification)。"""
        from sklearn.datasets import make_classification
        X, y = make_classification(
            n_samples=n_samples, n_features=4, n_informative=3,
            n_redundant=1, n_classes=n_classes,
            random_state=random_state
        )
        return X, y

    @staticmethod
    def clustering_data(n_samples: int = 300, n_clusters: int = 4,
                        random_state: int = 42) -> np.ndarray:
        """生成聚类演示数据 (使用 sklearn 的 make_blobs)。"""
        from sklearn.datasets import make_blobs
        X, _ = make_blobs(
            n_samples=n_samples, centers=n_clusters,
            n_features=2, random_state=random_state
        )
        return X

    @staticmethod
    def time_series_data(n_points: int = 200,
                         random_state: int = 42) -> Tuple[np.ndarray, np.ndarray]:
        """
        生成时间序列演示数据。
        y_t = 0.5*y_{t-1} + trend + seasonality + noise
        """
        rng = np.random.RandomState(random_state)
        t = np.arange(n_points)
        trend = 0.05 * t
        seasonality = 3 * np.sin(2 * np.pi * t / 20)
        noise = rng.randn(n_points) * 0.5
        y = trend + seasonality + noise

        # 自回归特征: X[t] = [y[t-1], y[t-2], y[t-3]]
        X = np.column_stack([
            np.roll(y, 1), np.roll(y, 2), np.roll(y, 3)
        ])
        X = X[3:]  # 去掉 NaN 行
        y_target = y[3:]
        return X, y_target


# ============================================================================
#  主流水线 (Pipeline Runner)
# ============================================================================

class ModelingPipeline:
    """
    数学建模一站式流水线。
    整合预处理 → 建模 → 评估 → 可视化 → 报告生成。
    """

    def __init__(self):
        self.preprocessor = DataPreprocessor()
        self.regression = RegressionModel()
        self.classification = ClassificationModel()
        self.clustering = ClusteringModel()
        self.optimization = OptimizationModel()
        self.evaluator = ModelEvaluator()
        self.selector = ModelSelector()
        self.visualizer = Visualizer()
        self.results: Dict[str, Any] = {}

    def run_regression(self, X: np.ndarray, y: np.ndarray,
                       model_type: str = 'linear',
                       test_size: float = 0.2,
                       output_dir: str = '.',
                       **kwargs) -> Dict[str, Any]:
        """运行回归建模完整流水线。"""
        print(f"\n{'='*60}")
        print(f" 回归建模: {model_type}")
        print(f"{'='*60}")

        # 1. 预处理
        print("[1/4] 数据预处理...")
        X_norm = self.preprocessor.normalize(X, method='zscore')

        # 2. 划分数据集
        X_train, X_test, y_train, y_test = self.preprocessor.train_test_split(
            X_norm, y, test_size=test_size
        )
        print(f"  训练集: {X_train.shape[0]} 样本, 测试集: {X_test.shape[0]} 样本")

        # 3. 自动模型选择或指定模型
        if model_type == 'auto':
            print("[2/4] 自动模型选择...")
            sel_result = self.selector.select_regressor(X_train, y_train)
            best_model = sel_result['best_model']
            print(f"  最佳模型: {sel_result['best_model_name']} (CV score: {sel_result['best_score']})")
        else:
            print(f"[2/4] 训练 {model_type} 模型...")
            self.regression.fit(X_train, y_train, model_type=model_type, **kwargs)

        # 4. 预测与评估
        print("[3/4] 评估模型...")
        if model_type == 'auto':
            y_pred = best_model.predict(X_test)
            metrics = self.evaluator.regression_metrics(y_test, y_pred)
        else:
            y_pred = self.regression.predict(X_test)
            metrics = self.evaluator.regression_metrics(y_test, y_pred)

        print(f"  MSE: {metrics['MSE']}, RMSE: {metrics['RMSE']}, R²: {metrics['R2']}")

        # 5. 可视化
        print("[4/4] 生成图表...")
        self.visualizer.regression_plot(
            y_test, y_pred,
            title=f'Regression ({model_type})',
            save_path=f'{output_dir}/regression_fit.png'
        )

        self.results['regression'] = {
            'model_type': model_type,
            'metrics': metrics,
            'predictions': y_pred.tolist()[:10]
        }
        print("  Done.\n")
        return self.results['regression']

    def run_classification(self, X: np.ndarray, y: np.ndarray,
                           model_type: str = 'rf',
                           test_size: float = 0.2,
                           output_dir: str = '.',
                           **kwargs) -> Dict[str, Any]:
        """运行分类建模完整流水线。"""
        print(f"\n{'='*60}")
        print(f" 分类建模: {model_type}")
        print(f"{'='*60}")

        # 1. 预处理
        print("[1/4] 数据预处理...")
        X_norm = self.preprocessor.normalize(X, method='zscore')

        # 2. 划分
        X_train, X_test, y_train, y_test = self.preprocessor.train_test_split(
            X_norm, y, test_size=test_size
        )
        print(f"  训练集: {X_train.shape[0]} 样本, 测试集: {X_test.shape[0]} 样本")

        # 3. 建模
        if model_type == 'auto':
            print("[2/4] 自动模型选择...")
            sel_result = self.selector.select_classifier(X_train, y_train)
            best_model = sel_result['best_model']
            print(f"  最佳模型: {sel_result['best_model_name']} (CV Acc: {sel_result['best_score']})")
            y_pred = best_model.predict(X_test)
        else:
            print(f"[2/4] 训练 {model_type} 分类器...")
            self.classification.fit(X_train, y_train, model_type=model_type, **kwargs)
            y_pred = self.classification.predict(X_test)

        # 4. 评估
        print("[3/4] 评估模型...")
        metrics = self.evaluator.classification_metrics(y_test, y_pred)
        print(f"  Accuracy: {metrics['Accuracy']}, F1: {metrics['F1']}")

        # 5. 可视化
        print("[4/4] 生成图表...")
        self.visualizer.classification_confusion(
            y_test, y_pred,
            title=f'Classification ({model_type})',
            save_path=f'{output_dir}/classification_cm.png'
        )

        self.results['classification'] = {
            'model_type': model_type,
            'metrics': metrics
        }
        print("  Done.\n")
        return self.results['classification']

    def run_clustering(self, X: np.ndarray,
                       model_type: str = 'kmeans',
                       output_dir: str = '.',
                       **kwargs) -> Dict[str, Any]:
        """运行聚类分析完整流水线。"""
        print(f"\n{'='*60}")
        print(f" 聚类分析: {model_type}")
        print(f"{'='*60}")

        # 1. 预处理
        print("[1/3] 数据预处理...")
        X_norm = self.preprocessor.normalize(X, method='zscore')
        print(f"  样本数: {X_norm.shape[0]}, 特征数: {X_norm.shape[1]}")

        # 2. 聚类
        print(f"[2/3] 执行 {model_type} 聚类...")
        labels = self.clustering.fit_predict(X_norm, model_type=model_type, **kwargs)
        n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
        print(f"  聚类数: {n_clusters}")

        # 3. 评估 & 可视化
        print("[3/3] 评估与可视化...")
        sil = self.clustering.silhouette(X_norm[:, :2] if X_norm.shape[1] > 2 else X_norm, labels)
        print(f"  Silhouette Score: {sil:.4f}")

        centroids = self.clustering.get_centroids()
        # 如果特征>2, 用前两个特征可视化
        X_viz = X_norm[:, :2]

        self.visualizer.cluster_scatter(
            X_viz, labels, centroids=centroids[:, :2] if centroids is not None else None,
            title=f'Clustering ({model_type}, Silhouette={sil:.3f})',
            save_path=f'{output_dir}/clustering_scatter.png'
        )

        self.results['clustering'] = {
            'model_type': model_type,
            'n_clusters': n_clusters,
            'silhouette_score': round(sil, 6),
            'cluster_counts': {int(k): int(v) for k, v in zip(*np.unique(labels, return_counts=True))}
        }
        print("  Done.\n")
        return self.results['clustering']

    def run_optimization(self, problem_type: str,
                         output_dir: str = '.',
                         **kwargs) -> Dict[str, Any]:
        """运行优化求解。"""
        print(f"\n{'='*60}")
        print(f" 优化求解: {problem_type}")
        print(f"{'='*60}")

        if problem_type == 'linear':
            result = self.optimization.linear_program(**kwargs)
        elif problem_type == 'nonlinear':
            result = self.optimization.nonlinear_program(**kwargs)
        elif problem_type == 'integer':
            result = self.optimization.integer_program_brute(**kwargs)
        else:
            raise ValueError(f"未知问题类型: {problem_type}")

        print(f"  成功: {result['success']}")
        if result['success']:
            print(f"  最优解 x: {result['x']}")
            print(f"  目标值: {result['fun']}")

        self.results['optimization'] = {
            'problem_type': problem_type,
            **{k: v for k, v in result.items() if k != 'message'}
        }
        print("  Done.\n")
        return self.results['optimization']

    def summary(self) -> str:
        """生成结果摘要。"""
        lines = ["=" * 60, " 数学建模结果摘要", "=" * 60]
        for task, result in self.results.items():
            lines.append(f"\n [{task.upper()}]")
            for key, val in result.items():
                if isinstance(val, dict):
                    lines.append(f"   {key}:")
                    for k, v in val.items():
                        lines.append(f"     {k}: {v}")
                elif isinstance(val, list) and len(str(val)) > 80:
                    lines.append(f"   {key}: (共 {len(val)} 项)")
                else:
                    lines.append(f"   {key}: {val}")
        lines.append("\n" + "=" * 60)
        return "\n".join(lines)


# ============================================================================
#  演示入口 (main)
# ============================================================================

def main():
    """
    完整演示: 依次运行回归、分类、聚类、优化任务的流水线。
    生成合成数据, 自动选择最佳模型, 评估并可视化。
    """
    import os

    output_dir = os.path.dirname(os.path.abspath(__file__))
    pipeline = ModelingPipeline()
    gen = DataGenerator()

    # ---------- 1. 回归演示 ----------
    print("\n" + "█" * 60)
    print("█  任务 1: 回归预测")
    print("█" * 60)
    X_reg, y_reg = gen.regression_data(n_samples=300, noise=0.3)
    pipeline.run_regression(
        X_reg, y_reg,
        model_type='auto',  # 自动选最佳模型
        test_size=0.2,
        output_dir=output_dir
    )

    # ---------- 2. 分类演示 ----------
    print("\n" + "█" * 60)
    print("█  任务 2: 分类问题")
    print("█" * 60)
    X_clf, y_clf = gen.classification_data(n_samples=400, n_classes=3)
    pipeline.run_classification(
        X_clf, y_clf,
        model_type='auto',  # 自动选最佳分类器
        test_size=0.2,
        output_dir=output_dir
    )

    # ---------- 3. 聚类演示 ----------
    print("\n" + "█" * 60)
    print("█  任务 3: 聚类分析")
    print("█" * 60)
    X_clus = gen.clustering_data(n_samples=300, n_clusters=4)
    pipeline.run_clustering(
        X_clus,
        model_type='kmeans',
        n_clusters=4,
        output_dir=output_dir
    )

    # 再用 DBSCAN 试一下
    pipeline.run_clustering(
        X_clus,
        model_type='dbscan',
        eps=0.8,
        min_samples=5,
        output_dir=output_dir
    )

    # ---------- 4. 优化演示 ----------
    print("\n" + "█" * 60)
    print("█  任务 4: 优化问题")
    print("█" * 60)

    # 4a. 线性规划: max z = 3x1 + 2x2
    # s.t. 2x1 + x2 <= 100, x1 + x2 <= 80, x1 <= 40, x1,x2 >= 0
    print("\n  [例1] 线性规划 - 生产计划问题")
    result_lp = pipeline.run_optimization(
        problem_type='linear',
        c=[3, 2],
        A_ub=[[2, 1], [1, 1], [1, 0]],
        b_ub=[100, 80, 40],
        bounds=[(0, None), (0, None)],
        maximize=True
    )
    print(f"  生产计划: x1={result_lp['x'][0]:.1f}, x2={result_lp['x'][1]:.1f}")
    print(f"  最大利润: {result_lp['fun']:.1f}")

    # 4b. 非线性规划: min f(x) = (x1-2)^2 + (x2-1)^2
    print("\n  [例2] 非线性规划 - 最小化函数")
    result_nlp = pipeline.run_optimization(
        problem_type='nonlinear',
        func=lambda x: (x[0] - 2)**2 + (x[1] - 1)**2,
        x0=[0, 0]
    )
    print(f"  最优解: x1={result_nlp['x'][0]:.4f}, x2={result_nlp['x'][1]:.4f}")

    # ---------- 汇总 ----------
    print(pipeline.summary())

    # ---------- 交叉验证演示 ----------
    print("\n" + "█" * 60)
    print("█  附加: 交叉验证演示")
    print("█" * 60)
    from sklearn.linear_model import Ridge
    cv_result = ModelEvaluator.cross_validation(
        Ridge(alpha=1.0), X_reg, y_reg,
        cv=5, scoring='neg_mean_squared_error', task='regression'
    )
    print(f"  Ridge 5折CV: Mean={cv_result['Mean']:.4f}, Std={cv_result['Std']:.4f}")

    # ---------- 网格搜索演示 ----------
    print("\n" + "█" * 60)
    print("█  附加: 网格搜索演示")
    print("█" * 60)
    gs_result = ModelEvaluator.grid_search(
        RandomForestRegressor(random_state=42),
        param_grid={'n_estimators': [50, 100], 'max_depth': [3, 5, None]},
        X=X_reg, y=y_reg,
        cv=3, scoring='neg_mean_squared_error'
    )
    print(f"  最佳参数: {gs_result['best_params']}")
    print(f"  最佳CV分数: {gs_result['best_score']:.4f}")

    pipeline.visualizer.close_all()
    print("\n" + "=" * 60)
    print(" 全部演示任务完成!")
    print("=" * 60)


if __name__ == '__main__':
    main()
