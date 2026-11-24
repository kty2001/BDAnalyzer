# 실기 함수 사용 예시

`scripts/build_practical_pages.py`가 읽어 실기 페이지(`pages/practical/t1~t3.html`)의 함수 카드에 붙이는 예시 코드 원자료.

- 서식: `## 작업형N` → `### 키` → 펜스 코드 블록 하나
- `### 키`는 `빅분기_실기_함수정리.md` 표의 함수 칸 문자열과 **똑같이** 쓴다. 카드와 연결하는 키라 한 글자라도 다르면 빌드가 실패한다
- 모든 예시는 직접 작성했다. 출처 사이트의 예시 답안 코드는 옮기지 않는다
- 1~3줄 (여러 함수를 묶은 행만 최대 6줄), 한 줄 40자 안팎. 예시의 문자열 안에는 `#`을 쓰지 않는다 (주석 강조 처리가 첫 `#`부터를 주석으로 본다)
- 작업형별 공통 변수는 각 `## 작업형N` 바로 아래 `> 변수:` 줄에 적고, 페이지 상단 안내로 그대로 나간다

## 작업형1

> 변수: `df`는 지역·상품·매출·수량·이름·코드·날짜(datetime)·시작·종료 열이 있는 판매 기록 표, `store`는 지역별 지점 정보 표

### `round()`
```python
# 소수 둘째 자리까지 반올림해 제출
round(df['매출'].mean(), 2)
df.groupby('지역')['매출'].mean().round(1)
```

### `.mean()`
```python
df['매출'].mean()
# 조건식의 평균 = 조건을 만족하는 비율
(df['매출'] >= 100).mean()
```

### `.sum()`
```python
(df['매출'] >= 100).sum()   # 개수
df[['매출', '수량']].sum(axis=1)  # 행 합계
```

### `.sort_values()`
```python
df.sort_values('매출', ascending=False)
```

### `.groupby()`
```python
df.groupby('지역')['매출'].mean()
df.groupby(['지역', '상품'])['매출'].sum()
```

### `.max()`
```python
df['매출'].max()
mn, mx = df['매출'].min(), df['매출'].max()
(df['매출'] - mn) / (mx - mn)  # Min-Max
```

### `len()`
```python
len(df[df['지역'] == '서울'])  # 서울 행 수
```

### `.head()`
```python
df.sort_values('매출').head(3)
# groupby 뒤에 쓰면 그룹별 앞 2행
df.groupby('지역').head(2)
```

### `.iloc[]`
```python
df.iloc[0]          # 첫 행
df['매출'].iloc[2]  # 세 번째 값
```

### `.value_counts()`
```python
df['지역'].value_counts()
df['지역'].value_counts(normalize=True)
```

### `int()`
```python
int(df['매출'].sum())  # 정수로 제출
float(df['매출'].mean())  # 실수로 제출
```

### `.idxmax()`
```python
s = df.groupby('지역')['매출'].sum()
s.idxmax()   # 합계가 가장 큰 지역
```

### `.index`
```python
s = df['지역'].value_counts()
s.index[0]   # 가장 많이 나온 지역
```

### `.isnull()`
```python
df.isnull().sum()  # 열별 결측 개수
df['매출'].isna().sum()  # isna도 같음
```

### `pd.to_datetime()`
```python
df['날짜'] = pd.to_datetime(df['날짜'])
```

### `.loc[]`
```python
df.loc[df['지역'] == '서울', '매출']
df.loc[df['매출'] > 100, ['지역', '매출']]
```

### `.quantile()`
```python
q1 = df['매출'].quantile(0.25)
q3 = df['매출'].quantile(0.75)
iqr = q3 - q1
```

### `.abs()`
```python
(df['매출'] - df['매출'].mean()).abs()
# 값 하나는 내장 abs
abs(df['매출'].mean() - df['매출'].median())
```

### `.fillna()`
```python
df['매출'] = df['매출'].fillna(0)
```

### `.dropna()`
```python
df.dropna(subset=['매출'])  # 매출 결측 행만 삭제
```

### `.median()`
```python
df['매출'].median()
```

### `.shape`
```python
df.shape  # (행 수, 열 수)
df.shape[0]  # 행 수
df.size  # 행 수 × 열 수
```

### `.transform()`
```python
# 지역 평균으로 결측 채우기
g = df.groupby('지역')['매출']
df['매출'].fillna(g.transform('mean'))
```

### `.str[]`
```python
df['코드'].str[:2]  # 앞 두 글자
df['코드'].str.split('-')  # 리스트로 나눔
df['코드'].str.split('-').str[1]  # 두 번째 조각
```

### `.columns`
```python
df.columns      # 열 이름 목록
df.columns[2]   # 세 번째 열 이름
```

### `.std()`
```python
m = df['매출'].mean()
s = df['매출'].std(ddof=0)  # 모표준편차
z = (df['매출'] - m) / s
```

### `.str.contains()`
```python
df[df['이름'].str.contains('김')]
```

### `.drop()`
```python
df.drop(columns=['코드'])
```

### `.dt.dayofweek`
```python
df['날짜'].dt.dayofweek  # 월=0 ~ 일=6
df[df['날짜'].dt.dayofweek >= 5]  # 주말
df['날짜'].dt.year
df['날짜'].dt.month
df['날짜'].dt.hour
```

### `.nunique()`
```python
df['상품'].nunique()   # 상품 종류 수
```

### `.str.len()`
```python
df['이름'].str.len()   # 글자 수
```

### `.astype()`
```python
df['수량'].astype(float)
(df['매출'] > 100).astype(int)  # True=1
```

### `.drop_duplicates()`
```python
df.drop_duplicates(subset=['지역'],
                   keep='last')
```

### `.dt.total_seconds()`
```python
diff = df['종료'] - df['시작']
diff.dt.total_seconds() / 60   # 분
```

### `.nlargest()`
```python
df.nlargest(3, '매출')   # 매출 상위 3행
```

### `.notna()`
```python
df[df['매출'].notna()]
df['매출'].notnull().sum()  # notnull도 같음
```

### `.replace()`
```python
df['지역'].replace({'서울': '수도권'})
```

### `.str.lower()`
```python
df['코드'].str.lower()
df['코드'].str.upper()
```

### `.str.replace()`
```python
df['코드'].str.replace('-', '')
```

### `.clip()`
```python
df['매출'].clip(upper=200)  # 200 초과는 200
```

### `.corr()`
```python
df.corr(numeric_only=True)
df['매출'].corr(df['수량'])
```

### `.count()`
```python
df['매출'].count()   # 결측 제외 개수
```

### `.melt()`
```python
df.melt(id_vars='지역',
        value_vars=['매출', '수량'],
        var_name='항목', value_name='값')
```

### `.pivot_table()` / `pd.pivot_table()`
```python
df.pivot_table(index='지역', columns='상품',
               values='매출', aggfunc='sum')
```

### `pd.crosstab()`
```python
pd.crosstab(df['지역'], df['상품'],
            normalize='index')  # 행 비율
```

### `pd.DataFrame()`
```python
pd.DataFrame({'지역': ['서울', '부산'],
              '매출': [100, 200]})
```

### `.select_dtypes()`
```python
df.select_dtypes(include='number')
```

### `.str.startswith()`
```python
df[df['코드'].str.startswith('AB')]
```

### `.var()`
```python
df['매출'].var()
```

### `.str.strip()`
```python
df['이름'] = df['이름'].str.strip()
```

### `.pct_change()`
```python
df['매출'].pct_change()  # 직전 대비 증감률
```

### `.rolling()`
```python
df['매출'].rolling(3).mean()  # 3개 이동평균
```

### `.set_index()`
```python
df.set_index('날짜')['매출']
```

### `pd.to_numeric()`
```python
# 숫자로 못 바꾸는 값은 NaN
pd.to_numeric(df['코드'], errors='coerce')
```

### `.agg()`
```python
df.groupby('지역').agg(
    total=('매출', 'sum'),
    n=('매출', 'count'))
```

### `.cumsum()`
```python
s = df['매출'].sort_values(ascending=False)
s.cumsum() / s.sum()   # 누적 비율
```

### `.rank()`
```python
df['매출'].rank(method='min',
               ascending=False)
```

### `np.select()`
```python
cond = [df['매출'] >= 200,
        df['매출'] >= 100]
np.select(cond, ['상', '중'], default='하')
```

### `pd.cut()`
```python
pd.cut(df['매출'], bins=[0, 100, 200, 400],
       labels=['저', '중', '고'])
```

### `.merge()`
```python
df.merge(store, on='지역', how='left')
```

### `.ffill()`
```python
df['매출'].ffill()   # 직전 값으로 채움
```

### `.interpolate()`
```python
df['매출'].interpolate()   # 선형 보간
```

### `.unique()`
```python
df['지역'].unique()
```

### `.resample()`
```python
s = df.set_index('날짜')['매출']
s.resample('W').sum()   # 주 단위 합계
```

### `.shift()`
```python
df['매출'] - df['매출'].shift(1)  # 직전 행 대비
```

### `.apply()` + `str.endswith()`
```python
df['코드'].apply(lambda x: x.endswith('2'))
```

## 작업형2

> 변수: `train`·`test`는 id·등급·나이·금액·가입일 열이 있는 표(train에만 타깃 `y`), `all_df`는 두 표를 합쳐 인코딩한 표, `X`·`X_test`는 인코딩을 마친 입력, `X_tr`·`X_val`·`y_tr`·`y_val`은 검증용 분할, `model`은 학습된 모델, `pred`는 검증 데이터 예측값, `pred_test`는 test 예측값

### `.shape`
```python
train.shape, test.shape
X.shape[1] == X_test.shape[1]  # 열 수 일치
```

### `.fit()`
```python
model.fit(X_tr, y_tr)
```

### `.pop()`
```python
y = train.pop('y')   # 타깃만 빼냄
```

### `.to_csv()`
```python
result = pd.DataFrame({'pred': pred_test})
result.to_csv('result.csv', index=False)
```

### `train_test_split()`
```python
X_tr, X_val, y_tr, y_val = train_test_split(
    X, y, test_size=0.2, random_state=0,
    stratify=y)   # stratify는 분류일 때
```

### `pd.get_dummies()`
```python
pd.get_dummies(test, columns=['등급'])
```

### `.predict()`
```python
pred = model.predict(X_val)
```

### `len()`
```python
n = len(train)
X = all_df.iloc[:n]       # 다시 train
X_test = all_df.iloc[n:]  # 다시 test
```

### `pd.concat()`
```python
all_df = pd.concat([train.drop(columns='y'),
                    test])
```

### `.drop()`
```python
train.drop(columns='id')
```

### `RandomForestClassifier()`
```python
RandomForestClassifier(random_state=0)
RandomForestRegressor(random_state=0)  # 회귀
```

### `LinearRegression()`
```python
model = LinearRegression()
model.fit(X_tr, y_tr)  # 트리 모델과 검증 점수 비교
```

### `.sum()`
```python
train.isnull().sum()  # 열별 결측 개수
train['나이'].isnull().mean()  # 결측 비율
```

### `f1_score()`
```python
f1_score(y_val, pred, average='macro')
```

### `.fillna()`
```python
train['등급'] = train['등급'].fillna('없음')
```

### `LGBMRegressor()`
```python
LGBMRegressor(random_state=0, verbose=-1)
LGBMClassifier(random_state=0, verbose=-1)  # 분류
```

### `.median()`
```python
med = train['나이'].median()
train['나이'] = train['나이'].fillna(med)
```

### `mean_squared_error()`
```python
mse = mean_squared_error(y_val, pred)
rmse = mse ** 0.5
root_mean_squared_error(y_val, pred)  # 바로 RMSE
```

### `.predict_proba()`
```python
proba = model.predict_proba(X_val)[:, 1]
roc_auc_score(y_val, proba)  # 확률을 넣음
```

### `.clip()`
```python
pred = pred.clip(0, None)  # 음수 예측은 0
```

### `pd.to_datetime()`
```python
d = pd.to_datetime(train['가입일'])
train['연'] = d.dt.year
train['월'] = d.dt.month
train['일'] = d.dt.day
train['요일'] = d.dt.dayofweek
train['시'] = d.dt.hour
```

### `accuracy_score()`
```python
accuracy_score(y_val, pred)
```

### `mean_squared_log_error()`
```python
msle = mean_squared_log_error(y_val, pred)
rmsle = msle ** 0.5
```

### `.astype()`
```python
X.astype(float)
```

### `mean_absolute_error()`
```python
mean_absolute_error(y_val, pred)
```

### `.drop_duplicates()`
```python
train = train.drop_duplicates()
```

### `XGBClassifier()` / `XGBRegressor()`
```python
model = XGBClassifier(random_state=0,
                      verbosity=0)
model.fit(X_tr, y_tr)
```

### `.dropna()`
```python
train = train.dropna(subset=['y'])
```

### `.mode()`
```python
m = train['등급'].mode()[0]   # 최빈값
train['등급'] = train['등급'].fillna(m)
```

### `mean_absolute_percentage_error()`
```python
mean_absolute_percentage_error(
    y_val, pred)
```

### `.duplicated()`
```python
train.duplicated().sum()   # 중복 행 수
```

### `pd.to_numeric()`
```python
pd.to_numeric(train['금액'],
              errors='coerce')
```

## 작업형3

> 변수: `df`는 키·몸무게·나이·점수·성별·그룹·합격(0/1) 열이 있는 표, `a`·`b`는 두 집단의 점수, `before`·`after`는 같은 대상의 전후 측정값, `model`은 `smf.ols('몸무게 ~ 키 + 나이', data=df).fit()`, `lmodel`은 `smf.logit('합격 ~ 점수 + 나이', data=df).fit()`, `res`는 `stats.ttest_ind(a, b)` 결과

### `round()`
```python
round(res.pvalue, 4)
```

### `.fit()`
```python
model = smf.ols('몸무게 ~ 키 + C(성별)',
                data=df).fit()  # C()는 범주형
```

### `.summary()`
```python
print(model.summary())  # 계수·p-값·R²
```

### `.mean()`
```python
df['점수'].mean()
(df['점수'] >= 70).mean()   # 비율
```

### `.params`
```python
model.params['키']  # 키의 회귀계수
model.pvalues  # 계수별 p-값
model.rsquared  # 결정계수 R²
```

### `.predict()`
```python
new = pd.DataFrame({'키': [170],
                    '나이': [30]})
model.predict(new)
```

### `len()`
```python
n = len(a)   # 표본 수
```

### `smf.logit()`
```python
lmodel = smf.logit('합격 ~ 점수 + 나이',
                   data=df).fit()
```

### `pd.DataFrame()`
```python
obs = pd.DataFrame([[30, 10], [20, 40]],
    index=['남', '여'],
    columns=['합격', '불합격'])
```

### `.loc[]`
```python
df.loc[df['성별'] == '남', '점수']
```

### `.sum()`
```python
(model.pvalues < 0.05).sum()  # 유의한 계수 수
```

### `stats.ttest_1samp()`
```python
stats.ttest_1samp(a, popmean=70,
                  alternative='less')
```

### `.corr()`
```python
df[['키', '몸무게']].corr(method='spearman')
```

### `stats.ttest_ind()`
```python
stats.ttest_ind(a, b, equal_var=True)
# 등분산이 아니면 Welch 검정
stats.ttest_ind(a, b, equal_var=False)
```

### `.astype()`
```python
(lmodel.predict(df) >= 0.5).astype(int)
```

### `.std()`
```python
se = a.std(ddof=1) / np.sqrt(len(a))  # 표준오차
a.var(ddof=1)  # 표본분산
```

### `np.exp()`
```python
np.exp(lmodel.params['점수'])   # 오즈비
```

### `stats.ttest_rel()`
```python
stats.ttest_rel(after, before,
                alternative='greater')
```

### `.groupby()`
```python
df.groupby('성별')['점수'].mean()
```

### `.index`
```python
p = model.pvalues
p[p < 0.05].index   # 유의한 변수 이름
```

### `.pvalue`
```python
res.statistic  # 검정통계량
res.pvalue  # p-값
```

### `.value_counts()`
```python
obs = df['그룹'].value_counts()  # 관측도수
exp = [len(df) / 3] * 3
stats.chisquare(f_obs=obs, f_exp=exp)
```

### `pd.crosstab()`
```python
tab = pd.crosstab(df['성별'], df['합격'])
c, p, dof, e = stats.chi2_contingency(tab)
```

### `stats.pearsonr()`
```python
r, p = stats.pearsonr(df['키'],
                      df['몸무게'])
```

### `.confidence_interval()`
```python
ci = res.confidence_interval(
    confidence_level=0.95)
ci.low, ci.high
```

### `.iloc[]`
```python
train = df.iloc[:30]   # 앞 30행은 학습
test = df.iloc[30:]
```

### `.dropna()`
```python
df = df.dropna(subset=['점수'])  # 결측 행 빼고 검정
df['점수'].isnull().sum()  # 결측 개수 확인
```

### `.llf`
```python
-2 * lmodel.llf   # 잔차이탈도
```

### `stats.bartlett()`
```python
stats.bartlett(a, b)   # 등분산 검정
```

### `stats.f_oneway()`
```python
g = df.groupby('그룹')['점수']
stats.f_oneway(*[v for _, v in g])
```

### `anova_lm()`
```python
m = smf.ols('점수 ~ C(그룹)', data=df).fit()
anova_lm(m)   # 분산분석표
```

### `stats.shapiro()`
```python
stats.shapiro(a)   # 정규성 검정
```

### `stats.kruskal()`
```python
g = df.groupby('그룹')['점수']
stats.kruskal(*[v for _, v in g])
```

### `stats.binom.sf()`, `stats.poisson.sf()`, `stats.norm.sf()`
```python
stats.binom.sf(3, n=10, p=0.2)  # P(X>3)
stats.poisson.sf(5, mu=3)       # P(X>5)
stats.norm.sf(1.96)             # P(Z>1.96)
```

### `proportions_ztest()`
```python
proportions_ztest(count=45, nobs=100,
                  value=0.5, prop_var=0.5)
```

### `.conf_int()`
```python
model.conf_int(alpha=0.05)  # 계수 95% 구간
```

### `.cov()`
```python
df['키'].cov(df['몸무게'])   # 공분산
```

### `.agg()`
```python
df.groupby('성별')['합격'].agg(
    ['sum', 'count'])
```

### `.size()`
```python
df.groupby(['성별', '그룹']).size()
```
