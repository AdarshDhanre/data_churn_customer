import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sqlite3
import warnings 
warnings.filterwarnings("ignore")


## Ecel _firlpath:

excel_file = 'customer_churn_data_raw.xlsx'

#create sql database
conn = sqlite3.connect('customer_churn.db')

#read  all sheet names from excel

# excel_data = pd.ExcelFile(excel_file)## replace from chatgpt

excel_file = r"C:\Users\adars\Downloads\DATA_ANALYTICS PROJECT\customer_churn_data_raw.xlsx"

excel_data = pd.ExcelFile(excel_file)

print(excel_data.sheet_names)


## loop through


for sheet in excel_data.sheet_names:
    df =  pd.read_excel(excel_file, sheet_name=  sheet)


df.to_sql(
    name=sheet,
    con=conn, 
    if_exists= 'replace',
    index=False
)

## close connection

conn.close()

# print("All sheets successfully converted into sqllite tables. ")


###data importing

conn = sqlite3.connect('customer_churn.db')
#sql query

sql_query = """ SELECT name
                FROM sqlite_master
                WHERE type = 'table';
 """
## read sql query

tables = pd.read_sql(sql_query, conn)


##create dataframe for each table

for table_name in tables['name']:
    df = pd.read_sql(f"SELECT * FROM {table_name}",conn )
    globals()[f"df_{table_name}"] = df
    # print(f"created dataframe: df_{table_name}")

##close connection

conn.close()



conn =  sqlite3.connect('customer_churn.db')
for table_name in tables['name']:
    # print(f"\nTable Name: {table_name}")

    ##get column

    columns_query = f"PRAGMA table_info({table_name});"
    colums =pd.read_sql(columns_query,conn)
    # print("colums: ")
    # print(colums['name'].tolist())

    ##close connection

conn.close()




# print(df_db_customer.head())
# print(df_db_customer.tail())


# print(df_db_customer.isna())

##rename

df_db_customer.rename(columns ={'name':'customer_name'}, inplace = True)

## drop colums

df_db_customer.drop(df_db_customer.columns[-2:],axis =1,inplace =  True)




##change data typr:
df_db_customer['dob'] = pd.to_datetime(df_db_customer['dob'])



##  data standardization

df_db_customer['gender'] = df_db_customer['gender'].replace({'Men' : 'Male',  'Women':'Female'})





##fixing missng value

# print(df_db_customer[df_db_customer['country'].isna()])

# country and state - unique value pair

# Creating state → country map from non-null rows
state_country_mapping = df_db_customer.dropna(subset=['country']).set_index('state')['country'].to_dict()

# Fill the missing country using State
df_db_customer['country'] = df_db_customer['country'].fillna(df_db_customer['state'].map(state_country_mapping))


# print(df_db_customer[df_db_customer['country'].isna()]) # no null value in country col

## suscription data

# print(df_db_subscription.head())
# print(df_db_subscription.tail())
# print(df_db_subscription.info())
# print(df_db_subscription)

## change the data type of it

date_col = ['subscription_start_date','renewal_date','cancellation_date']
df_db_subscription[date_col] =  df_db_subscription[date_col].apply(pd.to_datetime)
# print(df_db_subscription.info())

# print(df_db_support.head())
# print(df_db_support.tail())
# print(df_db_support.info())
# print(df_db_support)


#drop colummn

df_db_support.drop(df_db_support.columns[-2:],axis =1 ,inplace =True)
# print(df_db_support.info())
##change the data type

df_db_support['complaint_date'] = pd.to_datetime(df_db_support['complaint_date'])
# print(df_db_support.info())


## ENTIRE DATA IS CLEAN ###
### NEXT STEP FEATURE ENGINERRING AND DATA ANALYSIS  ###



##create a new col using exixting col - churn flag
#customer is churne if cancellation_date is not null 

df_db_subscription['churn_flag'] = np.where(df_db_subscription['cancellation_date'].notna(),1,0)
# print(df_db_subscription.head())


##merge Data frames --  joins

## first fix support table duplicates then merge
## note: while merging df's always check te shape before and after
df = (df_db_subscription
            .merge(df_db_customer, on = 'customerid', how= 'left')
            .merge(df_db_support, on = 'customerid', how= 'left') )

# print(df_db_subscription.shape)

# print('df_db_subscription unique value : ',  df_db_subscription['customerid'].nunique())
# print('df_db_customer unique value: ', df_db_customer['customerid'].nunique())
# print('df_db_upport unique value : ', df_db_support['customerid'].nunique())
# print('df_db_support all values :', df_db_support['customerid'].size)

# print(df_db_support)

df_db_support['complent_count'] =  df_db_support.groupby('customerid')['customerid'].transform('count')
df_db_support =  df_db_support.sort_values('complaint_date').drop_duplicates('customerid' , keep = 'last')
# print(df_db_support['customerid'].size)

## merge df


df = (df_db_subscription
      .merge(df_db_customer,  on = 'customerid',  how = 'left')
      .merge(df_db_support, on = 'customerid' , how =  'left'))
# print(df.shape)
# print(df.info())

## export dataframe to csv file

# df_excel_exporting = df.to_csv('exprotted_churn_data.csv', index =  False)
# print("exporting csv is successfully done : ",df_excel_exporting )

## data  analysis


## churn rate

churn_rate = df ['churn_flag'].mean()*100
# print("churn rate = ", round(churn_rate,  2), "%")

## retenion rate

retention_rate = 100 - churn_rate
# print("Retention Rate =  " ,round(retention_rate ,2),"%")

##churn by plane type

churn_by_plan = (df.groupby('plan_type')['churn_flag'].mean().mul(100).round(2).reset_index(name = 'churn_rate_pct'))
# print(churn_by_plan)


## 4a churn by state  + sum (revenue )& count of users

churn_by_state =  df.groupby ('state').agg(
    user_count= ('churn_flag', 'count'),
    churn_rate= ('churn_flag', 'mean'))


churn_by_state['churn_rate'] = (churn_by_state['churn_rate']*100).round(2)
                   
# print(churn_by_state)



##4b churn by subscription
churn_by_subscription =  df.groupby('subscription_type').agg(
    user_count = ('churn_flag', 'count'),
    churn_rate = ('churn_flag','mean'),
    churn_sum = ('churn_flag', 'sum'),
    total_revenue = ('monthly_charges','sum')
   
)

churn_by_subscription['churn_flag'] = (churn_by_subscription ['churn_rate']*100).round(2)
# print(churn_by_subscription)

## 5 ARPU - AVG revenue per user
arpu =  df['monthly_charges'].mean()
# print('ARPU = ' ,round(arpu, 2))



# homework - calculate customer age

df['customer_age'] = (
    pd.Timestamp.today().year - pd.to_datetime(df['dob']).dt.year

)
# print('customer_age = ',df['customer_age'] )


# 6. Avg Customer Tenure
# count of days users has used our service : cancellation date else current date
today = pd.Timestamp.today()

df['tenure_days'] = np.where(
        df['cancellation_date'].notna(),

    (df['cancellation_date'] - df['subscription_start_date']).dt.days,

    (today - df['subscription_start_date']).dt.days
)

avg_tenure = df['tenure_days'].mean()
# print("Avg Tenure (Days) = ", round(avg_tenure),0)


## revenue at risk - revenue lost from churned users
revenue_at_risk  = df.loc[df['churn_flag'] ==1, 'monthly_charges'].sum()
# print("Revenue  at risk (RS ' k ') = ",revenue_at_risk)


## 8 esclation rate

escalation_rate =  (df['escalations'] == 'Y').mean()*100
# print("Esclation Rate = ",round(escalation_rate,2),"%")

## AVG COMPLAINT PER USER


avg_complaints =  df['complent_count'].sum() / df ['customerid'].nunique()
# print("Avg complaints per user = ",round(avg_complaints, 2))


##10 correlation esclation vs churn

df['escalations'] =  np.where(df['escalations'] == 'Y',1,0) ## encoding string to boolean
corr_df = df[['escalations', 'churn_flag']].dropna()

correlation = corr_df['escalations'].corr(df['churn_flag'])
# print("correlation between esclation vs churn is  =" ,round(correlation,2 ))


conditions = [
    (df['churn_score'] < 50 ),
    (df['churn_score'] >=50) & (df['churn_score'] < 70),
    (df['churn_score'] >=70)
]

choices =  [ 'low ', 'med',  'high']

df['churn_risk'] = np.select(conditions, choices ,default= 'unkown')
# print('churn_risk detection = ',df['churn_risk'])



## data visualization using matplotib


 ## best practice to create a copy then work on it
df_visual = df.copy()
# print(df_visual.columns)


## 4.1 monthly churn (time serires kpi)

df_visual['cancellation_month'] = df_visual['cancellation_date'].dt.to_period('M')
churn_trend =df_visual[df_visual['churn_flag'] ==1].groupby('cancellation_month').size()


plt.figure(figsize= (8,3))
plt.plot(churn_trend.index.astype(str), churn_trend.values,  color= 'green',marker= 'o',linestyle = 'dashed' , linewidth =  2, markersize =12)

plt.title ('Monthly Churn Trend')
plt.xlabel('Month')
plt.ylabel('Churned Customers')
plt.show()


#4.2 churn rate by plane type

churn_plan = df_visual.groupby('plan_type')['churn_flag'].mean()


colors = ['yellow', 'purple', 'blue']
colors =  plt.cm.Set2(np.linspace(0, 1, len(churn_plan)))

plt.figure(figsize=(7,4))
plt.bar(churn_plan.index, churn_plan.values, color = colors )

plt.title('churn rate by plan type')
plt.xlabel('plan type')
plt.ylabel('churn rate ( % )')
plt.show()



#4.3 churn by state

churn_plan  = df_visual.groupby('state')['churn_flag'].mean()

#colors = ['yellow', 'green' , 'blue']
colors = plt.cm.Set2(np.linspace( 0, 1,  len(churn_plan))) 
plt.figure(figsize= (12,4))
plt.bar(churn_plan.index, churn_plan.values,  color=  colors)
plt.title ('churn rate by country')
plt.xlabel('state')
plt.ylabel('churn rate (%)')
plt.xticks(rotation =  45)
plt.show()


## visualization using seaborn

 ## heatmap (correlation matrix)
## encoding -  convert str to numerical so that we can find corr between features

# print(df_visual.columns)

visuals = df_visual[['plan_type', 'contract_type', 'churn_score', 'churn_flag', 'churn_risk', 'escalations']].head()
print(visuals)

# incorrect method of encoding - as numbers are not assigned based on priority

df_encoded =  df_visual[['plan_type', 'contract_type', 'churn_score', 'churn_flag', 'churn_risk', 'escalations']]
categorial_cols = [ 'plan_type' , 'contract_type', 'churn_risk']


for col in categorial_cols:
    df_encoded[col] =  df_encoded[col].astype('category').cat.codes


## heat map (correlation matrix)

sns.heatmap(df_encoded.corr() ,  annot= True)
plt.show()

## there aare som values in negative so set the prioriety

print('plan_type :' , df_visual['plan_type'].unique())
print('contract_type :' , df_visual['contract_type'].unique())
print('churn_risk :' , df_visual['churn_risk'].unique())

df_encoded = df_visual[['plan_type', 'contract_type', 'churn_score', 'churn_flag', 'churn_risk', 'escalations']]

order_mappings = {
    'plan_type': ['Basic', 'Standard', 'Premium'],
    'contract_type' :  ['Monthly' ,'Annual'],
    'churn_risk' : [ 'low', 'med', 'high']
}

for col , order in order_mappings.items():
    df_encoded[col] = pd.Categorical(df_encoded[col].astype('category'), categories=order ,  ordered=True).codes

visuals = df_visual[['plan_type', 'contract_type', 'churn_score', 'churn_flag', 'churn_risk', 'escalations']]
print(visuals.head())
print(df_encoded.head())


##heatmap  (correlation matrix)

sns.heatmap(df_encoded.corr() ,annot=True)
plt.show()


## pairplot - plot pairwise relatioonships in dataset

sns.pairplot(df_encoded)
plt.show()

## catplt/  facegrid plot -  multi dim comparison 

sns.catplot(data = df_visual, 
            x =  'plan_type',
            y =  'monthly_charges', 
            hue = 'gender', 
            col= 'churn_risk')
plt.show()

## pivote table

# Pivot Table

print(pd.pivot_table(
    df_visual,
    index='plan_type',
    values='churn_flag',
    aggfunc = 'mean'
)
)

## pivot table using multiple cols and agg 

x = pd.pivot_table(
    df_visual,
    index = 'plan_type' ,
    values = ['monthly_charges', 'customerid', 'churn_flag'], 
    aggfunc = {
        'monthly_charges' : 'sum',
        'customerid' : 'nunique',
        'churn_flag' : 'mean'
    }
)
print(x)